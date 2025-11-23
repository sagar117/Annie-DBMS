from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app import models, schemas, db
from typing import List

router = APIRouter(prefix="/api/agent-org-mapping", tags=["Agent-Org Mapping"])

def get_db():
    dbs = db.SessionLocal()
    try:
        yield dbs
    finally:
        dbs.close()

@router.get("/", response_model=List[schemas.AgentOrgMapping])
def get_mappings(db: Session = Depends(get_db)):
    return db.query(models.AgentOrgMapping).all()

@router.get("/org/{org_id}", response_model=List[schemas.AgentOrgMapping])
def get_mappings_by_org(org_id: int, db: Session = Depends(get_db)):
    return db.query(models.AgentOrgMapping).filter(models.AgentOrgMapping.org_id == org_id).all()

@router.post("/", response_model=schemas.AgentOrgMapping)
def create_mapping(mapping: schemas.AgentOrgMappingCreate, db: Session = Depends(get_db)):
    db_mapping = models.AgentOrgMapping(**mapping.dict())
    db.add(db_mapping)
    db.commit()
    db.refresh(db_mapping)
    return db_mapping

@router.put("/{mapping_id}", response_model=schemas.AgentOrgMapping)
def update_mapping(mapping_id: int, mapping: schemas.AgentOrgMappingUpdate, db: Session = Depends(get_db)):
    db_mapping = db.query(models.AgentOrgMapping).filter(models.AgentOrgMapping.id == mapping_id).first()
    if not db_mapping:
        raise HTTPException(status_code=404, detail="Mapping not found")
    for key, value in mapping.dict(exclude_unset=True).items():
        setattr(db_mapping, key, value)
    db.commit()
    db.refresh(db_mapping)
    return db_mapping

@router.delete("/{mapping_id}", response_model=dict)
def delete_mapping(mapping_id: int, db: Session = Depends(get_db)):
    db_mapping = db.query(models.AgentOrgMapping).filter(models.AgentOrgMapping.id == mapping_id).first()
    if not db_mapping:
        raise HTTPException(status_code=404, detail="Mapping not found")
    db.delete(db_mapping)
    db.commit()
    return {"detail": "Mapping deleted successfully"}