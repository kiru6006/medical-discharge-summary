from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.db import SystemSetting
from app.models.schemas import SystemConfigResponse, SystemConfigUpdate
from app.config import settings
from app.services.audit_service import AuditService

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/config", response_model=SystemConfigResponse)
def get_system_config(db: Session = Depends(get_db)):
    """Retrieve system configuration including home hospital settings."""
    name_s = db.query(SystemSetting).filter_by(key="home_hospital_name").first()
    city_s = db.query(SystemSetting).filter_by(key="home_hospital_city").first()
    
    return SystemConfigResponse(
        environment="development" if settings.DEBUG else "production",
        llm_provider="anthropic",
        storage="local",
        home_hospital_name=name_s.value if name_s else "Apollo Hospitals",
        home_hospital_city=city_s.value if city_s else "Chennai",
    )


@router.patch("/config", response_model=SystemConfigResponse)
def update_system_config(
    update_data: SystemConfigUpdate,
    db: Session = Depends(get_db)
):
    """Update system home hospital configuration."""
    audit = AuditService(db)
    
    if update_data.home_hospital_name is not None:
        name_s = db.query(SystemSetting).filter_by(key="home_hospital_name").first()
        if not name_s:
            name_s = SystemSetting(key="home_hospital_name", value=update_data.home_hospital_name, description="Configured Home Hospital")
            db.add(name_s)
        else:
            name_s.value = update_data.home_hospital_name

    if update_data.home_hospital_city is not None:
        city_s = db.query(SystemSetting).filter_by(key="home_hospital_city").first()
        if not city_s:
            city_s = SystemSetting(key="home_hospital_city", value=update_data.home_hospital_city, description="Configured Home Hospital City")
            db.add(city_s)
        else:
            city_s.value = update_data.home_hospital_city

    db.commit()

    audit.log(
        actor="System Admin",
        action="update_config",
        entity_type="system_setting",
        entity_id=1,
        description=f"Updated home hospital settings: {update_data.home_hospital_name or 'unchanged'}, {update_data.home_hospital_city or 'unchanged'}"
    )

    return get_system_config(db)
