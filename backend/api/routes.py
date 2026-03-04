from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from typing import Optional, Dict, Any, List
from pydantic import BaseModel
import json
import asyncio
from services.gemini_service import process_text_with_gemini
from services.file_parser import extract_text_from_file
import pandas as pd
import io
from fastapi.responses import StreamingResponse

# DB
from sqlalchemy.orm import Session
from models.database import SessionLocal, ConversionHistory

router = APIRouter()

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class TextProcessRequest(BaseModel):
    text: str
    custom_schema: Optional[Dict[str, Any]] = None

@router.post("/process/text")
async def process_text(request: TextProcessRequest, db: Session = Depends(get_db)):
    """
    Process raw text through Gemini to extract structured JSON data.
    """
    try:
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty.")
            
        result = process_text_with_gemini(request.text, request.custom_schema)
        
        # Save to History
        history_item = ConversionHistory(
            filename="Raw Text Input",
            input_size=len(request.text),
            output_data=json.dumps(result)
        )
        db.add(history_item)
        db.commit()
        
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/process/files")
async def process_files(
    files: List[UploadFile] = File(...), 
    custom_schema: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """
    Process multiple uploaded files (PDF, DOCX, TXT) individually to extract structured JSON data.
    """
    try:
        schema_dict = None
        if custom_schema:
            try:
                schema_dict = json.loads(custom_schema)
            except json.JSONDecodeError:
                raise HTTPException(status_code=400, detail="Invalid custom_schema JSON format.")

        results = []
        total_size = 0
        file_names = []

        async def process_single_file(f: UploadFile):
            contents = await f.read()
            # Run text extraction in a separate thread so it doesn't block the event loop
            try:
                extracted = await asyncio.to_thread(extract_text_from_file, f.filename, contents)
            except Exception as e:
                return {"filename": f.filename, "data": {"error": f"Extraction failed: {str(e)}"}, "size": len(contents)}
            
            # Run AI processing in a separate thread to allow concurrent API requests across the batch
            try:
                file_result = await asyncio.to_thread(process_text_with_gemini, extracted, schema_dict)
            except Exception as e:
                file_result = {"error": f"AI Processing Error: {str(e)}"}
                
            return {
                "filename": f.filename,
                "data": file_result,
                "size": len(extracted)
            }

        # Issue all requests to Gemini concurrently
        completed_files = await asyncio.gather(*(process_single_file(file) for file in files))
        
        for file_res in completed_files:
            file_names.append(file_res["filename"])
            total_size += file_res["size"]
            results.append({
                "filename": file_res["filename"],
                "data": file_res["data"]
            })
        
        joined_filenames = ", ".join(file_names)
        
        # Save to History
        history_item = ConversionHistory(
            filename=joined_filenames if len(joined_filenames) < 200 else f"{len(file_names)} files uploaded",
            input_size=total_size,
            output_data=json.dumps(results)
        )
        db.add(history_item)
        db.commit()
        
        return {
            "status": "success", 
            "filenames": file_names,
            "data": results,
            "is_batch": True
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history")
async def get_history(db: Session = Depends(get_db)):
    """Fetch the latest 50 extractions from the history"""
    records = db.query(ConversionHistory).order_by(ConversionHistory.timestamp.desc()).limit(50).all()
    # Format the response
    results = []
    for r in records:
        results.append({
            "id": r.id,
            "filename": r.filename,
            "input_size": r.input_size,
            "timestamp": r.timestamp,
            "output_data": json.loads(r.output_data)  # Parse string back to JSON
        })
    return {"status": "success", "data": results}


class ExportRequest(BaseModel):
    data: List[Dict[str, Any]]  # Expected to be a list of records for tabular export
    format: str # 'csv', 'xlsx'

@router.post("/export")
async def export_data(request: ExportRequest):
    """
    Export the extracted structured data into a downloadable format.
    """
    if request.format not in ['csv', 'xlsx']:
        raise HTTPException(status_code=400, detail="Unsupported format. Use 'csv' or 'xlsx'.")
        
    df = pd.DataFrame(request.data)
    
    stream = io.BytesIO()
    
    if request.format == 'csv':
        df.to_csv(stream, index=False)
        stream.seek(0)
        return StreamingResponse(
            stream, 
            media_type="text/csv", 
            headers={"Content-Disposition": "attachment; filename=export.csv"}
        )
    elif request.format == 'xlsx':
        with pd.ExcelWriter(stream, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False)
        stream.seek(0)
        return StreamingResponse(
            stream, 
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 
            headers={"Content-Disposition": "attachment; filename=export.xlsx"}
        )
