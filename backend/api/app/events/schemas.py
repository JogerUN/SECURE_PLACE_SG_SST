from typing import Literal

from pydantic import model_validator

from app.core.schemas import StrictInputModel


class ConfirmationInput(StrictInputModel):
    will_attend: bool
    reason: Literal["incapacidad", "vacaciones", "viaje", "otro"] | None = None

    @model_validator(mode="after")
    def reason_for_absence(self):
        if self.will_attend == (self.reason is not None):
            raise ValueError("El motivo se requiere exclusivamente para inasistencia")
        return self
