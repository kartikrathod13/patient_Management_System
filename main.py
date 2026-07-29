from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal,Optional
import json

app = FastAPI()


class Patient(BaseModel):
    id: Annotated[str,Field(...,description="ID of the Patient",examples=["P001"])]

    name: Annotated[str,Field(...,description="Name of the Patient")]

    city: Annotated[str,Field(...,description="City where the Patient is living")]

    age: Annotated[int,Field(...,gt=0,lt=120,description="Age of the Patient")]

    gender: Annotated[Literal["male", "female", "other"],Field(...,description="Gender of the Patient")]

    height: Annotated[float,Field(...,gt=0,description="Height of the Patient in meters")]

    weight: Annotated[float,Field(...,gt=0,description="Weight of the Patient in kilograms")]

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = self.weight / (self.height ** 2)
        return round(bmi, 2)

    @computed_field
    @property
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return "underweight"
        elif self.bmi < 25:
            return "normal"
        elif self.bmi < 30:
            return "overweight"
        else:
            return "obese"

class PatientUpdate(BaseModel):

    name: Annotated[Optional[str],Field(default=None)]
    city: Annotated[Optional[str],Field(default=None)]
    age: Annotated[Optional[int],Field(default=None, gt=0)]
    gender: Annotated[Optional[Literal["male", "female", "other"]],Field(default=None)]
    height: Annotated[Optional[float],Field(default=None, gt=0)]
    weight: Annotated[Optional[float],Field(default=None, gt=0)] 
 
# Load data from JSON file
def load_data():
    with open("patients.json", "r") as f:
        data = json.load(f)

    return data


# Save data to JSON file
def save_data(data):
    with open("patients.json", "w") as f:
        json.dump(data, f, indent=4)


# Home Page
@app.get("/")
def home():
    return {
        "message": "Patient Management System"
    }


# About Page
@app.get("/about")
def about():
    return {
        "message": "A fully functional API to manage patient records"
    }


# View All Patients
@app.get("/view")
def view():
    data = load_data()
    return data


# View Single Patient
@app.get("/patient/{patient_id}")
def view_patient(
    patient_id: str = Path(...,description="ID of the patient in the database",examples=["P001"])):
    data = load_data()

    if patient_id in data:
        return data[patient_id]

    raise HTTPException(status_code=404,detail="Patient not found")


# Sort Patients
@app.get("/sort")
def sort_patient(
    sort_by: str = Query(...,description="Sort on the basis of height, weight, or BMI"),
    order: str = Query("asc",description="Sort in ascending or descending order")):
    valid_fields = ["height", "weight", "bmi"]

    if sort_by not in valid_fields:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid field. Select from {valid_fields}"
        )

    if order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid order. Select from 'asc' or 'desc'"
        )

    data = load_data()

    sort_order = True if order == "desc" else False

    sorted_data = sorted(
        data.values(),
        key=lambda x: x.get(sort_by, 0),
        reverse=sort_order
    )

    return sorted_data


# Create Patient
@app.post("/create")
def create_patient(patient: Patient):

    # Load existing data
    data = load_data()

    # Check if the patient already exists
    if patient.id in data:
        raise HTTPException(status_code=400,detail="Patient already exists")

    # Convert Pydantic model to dictionary
    data[patient.id] = patient.model_dump(exclude=["id"])

    # Save updated data
    save_data(data)

    return JSONResponse(
        status_code=201,
        content={"message": "Patient created successfully"})

@app.put("/edit/{patient_id}")
def update_patient(patient_id: str,patient_update: PatientUpdate):
    data = load_data()

    # Check if patient exists
    if patient_id not in data:
        raise HTTPException(status_code=404,detail="Patient not found")

    # Existing patient data
    existing_patient_info = data[patient_id]

    # Convert update model into dictionary
    updated_patient_info = patient_update.model_dump(
        exclude_unset=True
    )

    # Update only the fields sent by the user
    for key, value in updated_patient_info.items():
        existing_patient_info[key] = value

    # Add ID temporarily so Patient model can validate everything
    existing_patient_info["id"] = patient_id

    # Create Pydantic object
    patient_pydantic_object = Patient(
        **existing_patient_info
    )

    # Convert back to dictionary
    existing_patient_info = patient_pydantic_object.model_dump(
        exclude={"id"}
    )

    # Save updated data
    data[patient_id] = existing_patient_info

    save_data(data)

    return JSONResponse(status_code=200,content={"message": "Patient updated successfully"})

@app.delete("/delete/{patient_id}")
def delete_patient(patient_id :str):
    
    #load data
    data=load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404,detail="Patient not found")
    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code =200 , content={"message" : "patient deleted"})