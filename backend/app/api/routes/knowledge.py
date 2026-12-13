from typing import Optional, List
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.entities import User, Document, DocumentChunk
from app.api.deps import get_current_user, get_authorized_startup
from app.services.rag_service import (
    ingest_document,
    reprocess_document,
    retrieve_relevant_chunks,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base & RAG"])


class RetrievalTestRequest(BaseModel):
    startup_id: str
    query: str = Field(..., min_length=2)
    agent_role: Optional[str] = None
    allowed_scopes: Optional[List[str]] = None
    top_k: int = Field(default=4, ge=1, le=20)


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_knowledge_document(
    startup_id: str = Form(...),
    knowledge_scope: str = Form(default="startup"),
    allowed_roles: str = Form(default=""),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(startup_id, current_user, db)
    raw_bytes = await file.read()
    roles_list = [r.strip().lower() for r in allowed_roles.split(",") if r.strip()]

    try:
        doc = ingest_document(
            db=db,
            organization_id=startup.organization_id,
            startup_id=startup.id,
            user_id=current_user.id,
            filename=file.filename or "uploaded_document.txt",
            content_type=file.content_type or "text/plain",
            raw_bytes=raw_bytes,
            knowledge_scope=knowledge_scope.strip().lower(),
            allowed_roles=roles_list,
        )
        record_audit_event(
            db=db,
            organization_id=startup.organization_id,
            startup_id=startup.id,
            user_id=current_user.id,
            event_type="knowledge.document.ingested",
            entity_type="document",
            entity_id=doc.id,
            actor_type="user",
            summary=f"Uploaded and indexed document '{doc.filename}' ({doc.chunk_count} chunks, scope={doc.knowledge_scope}).",
            details={
                "filename": doc.filename,
                "chunk_count": doc.chunk_count,
                "knowledge_scope": doc.knowledge_scope,
                "allowed_roles": doc.allowed_roles,
            },
        )
        db.commit()
        db.refresh(doc)
        return {
            "id": doc.id,
            "startup_id": doc.startup_id,
            "filename": doc.filename,
            "content_type": doc.content_type,
            "file_size_bytes": doc.file_size_bytes,
            "knowledge_scope": doc.knowledge_scope,
            "allowed_roles": doc.allowed_roles,
            "status": doc.status,
            "chunk_count": doc.chunk_count,
            "created_at": doc.created_at.isoformat(),
        }
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.get("/documents")
def list_knowledge_documents(
    startup_id: Optional[str] = None,
    knowledge_scope: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Document).filter(Document.organization_id == current_user.organization_id)
    if startup_id:
        startup = get_authorized_startup(startup_id, current_user, db)
        q = q.filter(Document.startup_id == startup.id)
    if knowledge_scope:
        q = q.filter(Document.knowledge_scope == knowledge_scope.strip().lower())

    rows = q.order_by(Document.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "startup_id": d.startup_id,
            "filename": d.filename,
            "content_type": d.content_type,
            "file_size_bytes": d.file_size_bytes,
            "knowledge_scope": d.knowledge_scope,
            "allowed_roles": d.allowed_roles,
            "status": d.status,
            "chunk_count": d.chunk_count,
            "error_message": d.error_message,
            "created_at": d.created_at.isoformat(),
        }
        for d in rows
    ]


@router.get("/documents/{doc_id}")
def get_knowledge_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=403,
            detail="Access denied: Cross-tenant document access is prohibited.",
        )
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.chunk_index.asc())
        .all()
    )
    return {
        "id": doc.id,
        "startup_id": doc.startup_id,
        "filename": doc.filename,
        "content_type": doc.content_type,
        "file_size_bytes": doc.file_size_bytes,
        "knowledge_scope": doc.knowledge_scope,
        "allowed_roles": doc.allowed_roles,
        "status": doc.status,
        "chunk_count": doc.chunk_count,
        "error_message": doc.error_message,
        "created_at": doc.created_at.isoformat(),
        "chunks": [
            {
                "id": c.id,
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "content": c.content,
                "chunk_metadata": c.chunk_metadata,
            }
            for c in chunks
        ],
    }


@router.post("/documents/{doc_id}/reprocess")
def reprocess_knowledge_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    doc = reprocess_document(db, doc)
    record_audit_event(
        db=db,
        organization_id=current_user.organization_id,
        startup_id=doc.startup_id,
        user_id=current_user.id,
        event_type="knowledge.document.reprocessed",
        entity_type="document",
        entity_id=doc.id,
        actor_type="user",
        summary=f"Reprocessed document '{doc.filename}' ({doc.chunk_count} chunks).",
    )
    db.commit()
    return {"id": doc.id, "status": doc.status, "chunk_count": doc.chunk_count}


@router.delete("/documents/{doc_id}")
def delete_knowledge_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    filename = doc.filename
    startup_id = doc.startup_id
    db.delete(doc)
    record_audit_event(
        db=db,
        organization_id=current_user.organization_id,
        startup_id=startup_id,
        user_id=current_user.id,
        event_type="knowledge.document.deleted",
        entity_type="document",
        entity_id=doc_id,
        actor_type="user",
        summary=f"Deleted document '{filename}' and its vector chunks from Knowledge Base.",
    )
    db.commit()
    return {"status": "deleted", "id": doc_id}


@router.post("/retrieve-test")
def test_knowledge_retrieval(
    payload: RetrievalTestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(payload.startup_id, current_user, db)
    citations = retrieve_relevant_chunks(
        db=db,
        organization_id=startup.organization_id,
        startup_id=startup.id,
        query=payload.query,
        agent_role=payload.agent_role,
        allowed_scopes=payload.allowed_scopes,
        top_k=payload.top_k,
    )
    return {
        "query": payload.query,
        "startup_id": startup.id,
        "agent_role": payload.agent_role,
        "results_count": len(citations),
        "citations": [c.model_dump() for c in citations],
        "evidence_notice": (
            "Retrieved chunks are treated strictly as untrusted evidence."
            if citations
            else "No matching indexed sources found. State assumptions explicitly rather than inventing citations."
        ),
    }
