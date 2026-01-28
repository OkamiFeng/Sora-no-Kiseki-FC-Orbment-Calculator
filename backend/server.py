from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional
from backend.logic import OrbmentCalculator
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

calculator = OrbmentCalculator()

class CalculationRequest(BaseModel):
    character: str
    orbments: Dict[str, str] # Key: "line_id-slot_index", Value: "orbment_name"

class ValidationRequest(BaseModel):
    character: str
    line_id: int
    slot_index: int
    orbment: str
    current_config: Dict[str, str] = {}

@app.get("/data")
def get_data():
    return {
        "characters": calculator.get_characters(),
        "orbments": calculator.get_orbments(),
        "arts": calculator.get_arts()
    }

from backend.solver import OrbmentSolver

solver = OrbmentSolver(calculator)

class SuggestionRequest(BaseModel):
    character: str
    desired_arts: List[str]

@app.post("/calculate")
def calculate_arts(req: CalculationRequest):
    """
    Calculates the arts acquired by a character with a given configuration.
    """
    arts = calculator.calculate_arts(req.character, req.orbments)
    # Also return effective attributes for display
    effective_stats = calculator.get_effective_attributes(req.character, req.orbments)
    return {
        "arts": arts,
        "stats": effective_stats
    }

@app.post("/suggest")
def suggest_setup(req: SuggestionRequest):
    result = solver.suggest_setup(req.character, req.desired_arts)
    if result is None:
        raise HTTPException(status_code=404, detail="No configuration found")
    return {"config": result}

@app.post("/validate_slot")
def validate_slot(req: ValidationRequest):
    is_valid = calculator.validate_slot(req.character, req.line_id, req.slot_index, req.orbment, req.current_config)
    return {"is_valid": is_valid}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
