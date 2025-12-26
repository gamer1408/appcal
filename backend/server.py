from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
import uuid
from datetime import datetime
import base64
from io import BytesIO
from PIL import Image
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

load_dotenv()

# Initialize FastAPI
app = FastAPI(title="Nutrition Intelligence API")

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB Configuration
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "nutrition_intelligence_db")
EMERGENT_LLM_KEY = os.getenv("EMERGENT_LLM_KEY", "")

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

# Collections
users_collection = db["users"]
scans_collection = db["scans"]

# Pydantic Models
class UserProfile(BaseModel):
    user_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    age: int
    gender: str  # "male" or "female"
    weight: float  # in kg
    height: float  # in cm
    activity_level: str  # "sedentary", "light", "moderate", "active", "very_active"
    goal_weight: Optional[float] = None  # in kg
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    activity_level: Optional[str] = None
    goal_weight: Optional[float] = None

class FoodScan(BaseModel):
    scan_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    image_base64: str
    analysis_result: dict
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

class FoodAnalysisRequest(BaseModel):
    user_id: str
    image_base64: str

# Helper Functions
def calculate_bmr(weight: float, height: float, age: int, gender: str) -> float:
    """Calculate Basal Metabolic Rate using Mifflin-St Jeor Equation"""
    if gender.lower() == "male":
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    return bmr

def calculate_tdee(bmr: float, activity_level: str) -> float:
    """Calculate Total Daily Energy Expenditure"""
    activity_multipliers = {
        "sedentary": 1.2,
        "light": 1.375,
        "moderate": 1.55,
        "active": 1.725,
        "very_active": 1.9
    }
    return bmr * activity_multipliers.get(activity_level.lower(), 1.2)

def calculate_calorie_goal(tdee: float, current_weight: float, goal_weight: Optional[float]) -> dict:
    """Calculate daily calorie goal based on weight goal"""
    if not goal_weight:
        return {
            "daily_calories": round(tdee),
            "goal_type": "maintain",
            "description": "Maintain current weight"
        }
    
    weight_difference = goal_weight - current_weight
    
    if weight_difference < -0.5:  # Lose weight
        # Safe deficit: 500 calories per day = ~0.5kg per week
        daily_calories = tdee - 500
        return {
            "daily_calories": round(max(daily_calories, 1200)),  # Don't go below 1200
            "goal_type": "lose",
            "description": f"Lose weight ({abs(weight_difference):.1f} kg to goal)"
        }
    elif weight_difference > 0.5:  # Gain weight
        # Safe surplus: 500 calories per day = ~0.5kg per week
        daily_calories = tdee + 500
        return {
            "daily_calories": round(daily_calories),
            "goal_type": "gain",
            "description": f"Gain weight ({weight_difference:.1f} kg to goal)"
        }
    else:
        return {
            "daily_calories": round(tdee),
            "goal_type": "maintain",
            "description": "Maintain current weight"
        }

async def analyze_food_with_ai(image_base64: str) -> dict:
    """Analyze food image using GPT-4o with vision"""
    try:
        # Create LLM chat instance
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=str(uuid.uuid4()),
            system_message="You are a nutrition intelligence assistant. Analyze food labels and ingredients to provide detailed nutrition information and health impact analysis."
        ).with_model("openai", "gpt-4o")
        
        # Create image content
        image_content = ImageContent(image_base64=image_base64)
        
        # Detailed prompt for nutrition analysis
        prompt = """Analyze this food product image and provide a comprehensive nutrition intelligence report.

Please provide the following information in a structured JSON format:

1. **Product Name**: Identify the product name
2. **Nutrition Facts** (per serving):
   - Calories
   - Total Fat (g)
   - Saturated Fat (g)
   - Trans Fat (g)
   - Cholesterol (mg)
   - Sodium (mg)
   - Total Carbohydrates (g)
   - Dietary Fiber (g)
   - Sugars (g)
   - Added Sugars (g)
   - Protein (g)
   - Serving Size

3. **Ingredients List**: List all ingredients

4. **Additives & Preservatives**: Identify any additives, preservatives, or E-numbers

5. **Short-term Health Impact** (What happens within hours of consumption):
   - Blood sugar response
   - Energy levels
   - Digestive effects
   - Immediate physiological changes

6. **Long-term Health Impact** (Effects of regular consumption over months/years):
   - Metabolic effects
   - Cardiovascular impact
   - Inflammatory response
   - Organ stress (liver, pancreas, kidneys)
   - Disease risk factors

7. **Cumulative Risk Score**: Rate the long-term risk if consumed frequently (1-10, where 10 is highest risk)

8. **Ingredient Reputation**:
   - List concerning ingredients with their risk level (Safe/Caution/Avoid)
   - Explain why each concerning ingredient matters

9. **Human-Friendly Summary**: Explain in simple terms what this food does to your body over time

10. **Health Recommendation**: Safe consumption frequency (daily, few times per week, occasionally, avoid)

Respond with a valid JSON object only. If the image doesn't show a nutrition label or food product, respond with an error message in the JSON."""
        
        # Send message with image
        user_message = UserMessage(
            text=prompt,
            file_contents=[image_content]
        )
        
        response = await chat.send_message(user_message)
        
        # Parse response
        try:
            # Try to extract JSON from response
            import json
            response_text = response.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            analysis_data = json.loads(response_text)
            
            return {
                "success": True,
                "analysis": analysis_data
            }
        except json.JSONDecodeError:
            # If JSON parsing fails, return raw response
            return {
                "success": True,
                "analysis": {
                    "raw_response": response,
                    "note": "AI response was not in JSON format"
                }
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

# API Endpoints

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "Nutrition Intelligence API"}

@app.post("/api/users")
async def create_user(user: UserProfile):
    """Create a new user profile"""
    try:
        user_dict = user.dict()
        
        # Check if user already exists
        existing_user = await users_collection.find_one({"user_id": user.user_id})
        if existing_user:
            raise HTTPException(status_code=400, detail="User already exists")
        
        # Calculate BMR, TDEE, and calorie goal
        bmr = calculate_bmr(user.weight, user.height, user.age, user.gender)
        tdee = calculate_tdee(bmr, user.activity_level)
        calorie_goal = calculate_calorie_goal(tdee, user.weight, user.goal_weight)
        
        user_dict["bmr"] = round(bmr, 2)
        user_dict["tdee"] = round(tdee, 2)
        user_dict["calorie_goal"] = calorie_goal
        
        await users_collection.insert_one(user_dict)
        
        # Remove MongoDB _id field before returning
        user_dict.pop("_id", None)
        
        return {
            "message": "User profile created successfully",
            "user": user_dict
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/users/{user_id}")
async def get_user(user_id: str):
    """Get user profile by ID"""
    user = await users_collection.find_one({"user_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.pop("_id", None)
    return {"user": user}

@app.put("/api/users/{user_id}")
async def update_user(user_id: str, updates: UserProfileUpdate):
    """Update user profile"""
    user = await users_collection.find_one({"user_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    update_data = {k: v for k, v in updates.dict().items() if v is not None}
    
    if update_data:
        # Recalculate BMR, TDEE, and calorie goal if relevant fields updated
        if any(key in update_data for key in ["weight", "height", "age", "gender", "activity_level", "goal_weight"]):
            updated_user = {**user, **update_data}
            bmr = calculate_bmr(
                updated_user["weight"],
                updated_user["height"],
                updated_user["age"],
                updated_user["gender"]
            )
            tdee = calculate_tdee(bmr, updated_user["activity_level"])
            calorie_goal = calculate_calorie_goal(
                tdee,
                updated_user["weight"],
                updated_user.get("goal_weight")
            )
            
            update_data["bmr"] = round(bmr, 2)
            update_data["tdee"] = round(tdee, 2)
            update_data["calorie_goal"] = calorie_goal
        
        await users_collection.update_one(
            {"user_id": user_id},
            {"$set": update_data}
        )
    
    updated_user = await users_collection.find_one({"user_id": user_id})
    updated_user.pop("_id", None)
    
    return {
        "message": "User profile updated successfully",
        "user": updated_user
    }

@app.post("/api/analyze-food")
async def analyze_food(request: FoodAnalysisRequest):
    """Analyze food from image using AI"""
    try:
        # Verify user exists
        user = await users_collection.find_one({"user_id": request.user_id})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Analyze food with AI
        analysis_result = await analyze_food_with_ai(request.image_base64)
        
        if not analysis_result["success"]:
            raise HTTPException(status_code=500, detail=analysis_result.get("error", "Analysis failed"))
        
        # Save scan to database
        scan = FoodScan(
            user_id=request.user_id,
            image_base64=request.image_base64[:100] + "...",  # Store truncated version to save space
            analysis_result=analysis_result["analysis"]
        )
        
        scan_dict = scan.dict()
        await scans_collection.insert_one(scan_dict)
        
        # Remove MongoDB _id field
        scan_dict.pop("_id", None)
        
        return {
            "message": "Food analyzed successfully",
            "scan_id": scan.scan_id,
            "analysis": analysis_result["analysis"],
            "user_daily_goal": user.get("calorie_goal", {})
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/scans/{user_id}")
async def get_user_scans(user_id: str, limit: int = 20):
    """Get user's scan history"""
    scans = await scans_collection.find(
        {"user_id": user_id}
    ).sort("timestamp", -1).limit(limit).to_list(length=limit)
    
    for scan in scans:
        scan.pop("_id", None)
        scan.pop("image_base64", None)  # Don't send full images in history
    
    return {"scans": scans}

@app.get("/api/scans/detail/{scan_id}")
async def get_scan_detail(scan_id: str):
    """Get detailed scan information"""
    scan = await scans_collection.find_one({"scan_id": scan_id})
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    scan.pop("_id", None)
    return {"scan": scan}

@app.delete("/api/users/{user_id}")
async def delete_user(user_id: str):
    """Delete user profile and all associated scans"""
    result = await users_collection.delete_one({"user_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Delete all user's scans
    await scans_collection.delete_many({"user_id": user_id})
    
    return {"message": "User and associated data deleted successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)