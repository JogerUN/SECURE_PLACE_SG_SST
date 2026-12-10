from datetime import date, datetime

from pydantic import (
    Field,
    model_validator,
)

from app.core.schemas import ORMModel, StrictInputModel


class SociodemographicData(StrictInputModel):
    edad: int | None = Field(default=None, ge=0, le=130)
    genero: str | None = Field(default=None, max_length=80)
    escolaridad: str | None = Field(default=None, max_length=150)
    estrato: int | None = Field(default=None, ge=0, le=10)
    estado_civil: str | None = Field(default=None, max_length=80)
    contacto_emergencia: str | None = Field(default=None, max_length=500)


class HealthData(StrictInputModel):
    alergias_relevantes: str | None = Field(default=None, max_length=5000)


class ContractData(StrictInputModel):
    tipo_contrato: str | None = Field(default=None, max_length=150)
    modalidad_trabajo: str | None = Field(default=None, max_length=150)
    eps: str | None = Field(default=None, max_length=200)
    antiguedad: str | None = Field(default=None, max_length=150)


class ArlData(StrictInputModel):
    entidad_arl: str | None = Field(default=None, max_length=200)


class PsychosocialData(StrictInputModel):
    fecha_aplicacion_oficial: date | None = None
    nivel_intralaboral: str | None = Field(default=None, max_length=150)
    nivel_extralaboral: str | None = Field(default=None, max_length=150)
    proxima_aplicacion: date | None = None


class EmployeeProfileFields(StrictInputModel):
    nombres: str = Field(min_length=1, max_length=100)
    apellidos: str = Field(min_length=1, max_length=100)
    cedula: str = Field(min_length=1, max_length=50)
    cargo: str = Field(min_length=1, max_length=150)
    datos_sociodemograficos: SociodemographicData | None = None
    datos_salud: HealthData | None = None
    contrato_modalidad: ContractData | None = None
    arl_info: ArlData | None = None
    datos_psicosociales: PsychosocialData | None = None


class EmployeeProfileCreate(EmployeeProfileFields):
    user_id: int = Field(gt=0)


class EmployeeProfileUpdate(StrictInputModel):
    nombres: str | None = Field(default=None, min_length=1, max_length=100)
    apellidos: str | None = Field(default=None, min_length=1, max_length=100)
    cedula: str | None = Field(default=None, min_length=1, max_length=50)
    cargo: str | None = Field(default=None, min_length=1, max_length=150)
    datos_sociodemograficos: SociodemographicData | None = None
    datos_salud: HealthData | None = None
    contrato_modalidad: ContractData | None = None
    arl_info: ArlData | None = None
    datos_psicosociales: PsychosocialData | None = None


class EmployeeProfileResponse(ORMModel):
    id_empleado: int
    nombres: str
    apellidos: str
    correo: str
    rol: str
    cedula: str | None
    cargo: str | None
    foto_disponible: bool
    datos_sociodemograficos: SociodemographicData | None
    datos_salud: HealthData | None
    contrato_modalidad: ContractData | None
    arl_info: ArlData | None
    datos_psicosociales: PsychosocialData | None
    capacitaciones_registradas: list["EmployeeTrainingResponse"]

    @model_validator(mode="before")
    @classmethod
    def from_profile(cls, value):
        if hasattr(value, "user"):
            return {
                "id_empleado": value.user_id,
                "nombres": value.nombres,
                "apellidos": value.apellidos,
                "correo": value.user.email,
                "rol": value.user.role,
                "cedula": value.cedula,
                "cargo": value.cargo,
                "foto_disponible": bool(value.photo_key),
                "datos_sociodemograficos": value.datos_sociodemograficos,
                "datos_salud": value.datos_salud,
                "contrato_modalidad": value.contrato_modalidad,
                "arl_info": value.arl_info,
                "datos_psicosociales": value.datos_psicosociales,
                "capacitaciones_registradas": getattr(value, "capacitaciones_registradas", []),
            }
        return value


class EmployeeProfileSummaryResponse(ORMModel):
    id_empleado: int
    nombres: str
    apellidos: str
    correo: str
    rol: str
    cedula: str | None
    cargo: str | None

    @model_validator(mode="before")
    @classmethod
    def from_profile(cls, value):
        if hasattr(value, "user"):
            return {
                "id_empleado": value.user_id,
                "nombres": value.nombres,
                "apellidos": value.apellidos,
                "correo": value.user.email,
                "rol": value.user.role,
                "cedula": value.cedula,
                "cargo": value.cargo,
            }
        return value


class EmployeeTrainingResponse(ORMModel):
    id: int
    title: str
    topic: str
    instructor: str
    starts_at: datetime
    ends_at: datetime
    status: str
    attended: bool
    recorded_at: datetime
