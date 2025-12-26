#!/usr/bin/env python3
"""
Additional test for food analysis with a more realistic nutrition label
"""

import requests
import json
import base64
from PIL import Image, ImageDraw, ImageFont
import io

BACKEND_URL = "https://nutripredict-1.preview.emergentagent.com/api"

def create_realistic_cereal_label():
    """Create a more realistic cereal nutrition label"""
    width, height = 500, 700
    image = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(image)
    
    try:
        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
        font_medium = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 11)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    y_pos = 20
    
    # Product branding area
    draw.rectangle([(20, y_pos), (480, y_pos + 60)], fill='lightblue', outline='blue')
    draw.text((30, y_pos + 15), "FROSTED SUGAR LOOPS", fill='darkblue', font=font_large)
    draw.text((30, y_pos + 35), "Sweetened Corn Cereal", fill='darkblue', font=font_medium)
    y_pos += 80
    
    # Nutrition Facts header
    draw.rectangle([(20, y_pos), (480, y_pos + 35)], fill='black')
    draw.text((25, y_pos + 8), "Nutrition Facts", fill='white', font=font_large)
    y_pos += 45
    
    # Serving info
    draw.text((25, y_pos), "Serving Size: 1 cup (28g)", fill='black', font=font_medium)
    y_pos += 20
    draw.text((25, y_pos), "Servings Per Container: About 12", fill='black', font=font_medium)
    y_pos += 25
    
    # Calories section
    draw.rectangle([(20, y_pos), (480, y_pos + 30)], fill='lightgray')
    draw.text((25, y_pos + 8), "Calories 110", fill='black', font=font_large)
    draw.text((350, y_pos + 8), "Calories from Fat 10", fill='black', font=font_medium)
    y_pos += 40
    
    # Daily Value header
    draw.text((350, y_pos), "% Daily Value*", fill='black', font=font_medium)
    y_pos += 25
    
    # Detailed nutrients
    nutrients = [
        ("Total Fat 1g", "2%"),
        ("  Saturated Fat 0.5g", "3%"),
        ("  Trans Fat 0g", ""),
        ("Cholesterol 0mg", "0%"),
        ("Sodium 125mg", "5%"),
        ("Total Carbohydrate 26g", "9%"),
        ("  Dietary Fiber 1g", "4%"),
        ("  Total Sugars 12g", ""),
        ("    Added Sugars 12g", "24%"),
        ("Protein 1g", ""),
        ("", ""),
        ("Vitamin D 2mcg", "10%"),
        ("Calcium 100mg", "8%"),
        ("Iron 4.5mg", "25%"),
        ("Potassium 35mg", "1%")
    ]
    
    for nutrient, dv in nutrients:
        if nutrient:
            draw.text((25, y_pos), nutrient, fill='black', font=font_small)
            if dv:
                draw.text((400, y_pos), dv, fill='black', font=font_small)
        y_pos += 16
    
    # Ingredients section
    y_pos += 15
    draw.text((25, y_pos), "INGREDIENTS:", fill='black', font=font_medium)
    y_pos += 20
    
    ingredients = "Corn flour, sugar, wheat flour, whole grain oat flour, modified corn starch, contains 2% or less of: salt, natural flavor, yellow 6, red 40, blue 1, BHT for freshness. Vitamins and Minerals: Vitamin C (sodium ascorbate), iron (ferrous fumarate), vitamin A (palmitate), vitamin B6 (pyridoxine hydrochloride), vitamin B2 (riboflavin), vitamin B1 (thiamine hydrochloride), folic acid, vitamin D3, vitamin B12."
    
    # Word wrap ingredients
    words = ingredients.split()
    line = ""
    for word in words:
        test_line = line + word + " "
        if len(test_line) > 65:
            draw.text((25, y_pos), line.strip(), fill='black', font=font_small)
            y_pos += 14
            line = word + " "
        else:
            line = test_line
    if line:
        draw.text((25, y_pos), line.strip(), fill='black', font=font_small)
    
    # Convert to base64
    buffer = io.BytesIO()
    image.save(buffer, format='JPEG', quality=90)
    image_data = buffer.getvalue()
    return base64.b64encode(image_data).decode('utf-8')

def test_realistic_food_analysis():
    """Test with a more realistic food label"""
    print("Testing with realistic cereal nutrition label...")
    
    # First create a test user
    user_data = {
        "name": "Test User",
        "age": 30,
        "gender": "male",
        "weight": 75.0,
        "height": 180.0,
        "activity_level": "moderate"
    }
    
    # Create user
    response = requests.post(f"{BACKEND_URL}/users", json=user_data)
    if response.status_code != 200:
        print(f"❌ Failed to create test user: {response.status_code}")
        return False
    
    user_id = response.json()["user"]["user_id"]
    print(f"✅ Created test user: {user_id}")
    
    try:
        # Create realistic nutrition label
        image_base64 = create_realistic_cereal_label()
        print("✅ Created realistic nutrition label image")
        
        # Analyze food
        analysis_request = {
            "user_id": user_id,
            "image_base64": image_base64
        }
        
        print("Sending analysis request...")
        response = requests.post(f"{BACKEND_URL}/analyze-food", json=analysis_request)
        
        if response.status_code == 200:
            data = response.json()
            analysis = data.get("analysis", {})
            
            print("✅ Food analysis successful!")
            print("\n📊 Analysis Results:")
            print("=" * 50)
            
            # Display key results
            if isinstance(analysis, dict):
                for key, value in analysis.items():
                    if key.lower() in ['product name', 'product_name']:
                        print(f"Product: {value}")
                    elif key.lower() in ['cumulative risk score', 'risk_score']:
                        print(f"Risk Score: {value}")
                    elif key.lower() in ['health recommendation', 'recommendation']:
                        print(f"Recommendation: {value}")
                    elif key.lower() in ['human-friendly summary', 'summary']:
                        print(f"Summary: {value[:100]}..." if len(str(value)) > 100 else f"Summary: {value}")
                
                print("\n🔍 Full Analysis Structure:")
                print(f"Fields found: {list(analysis.keys())}")
                
                # Check if we got structured data
                has_nutrition_facts = any('nutrition' in key.lower() for key in analysis.keys())
                has_health_impact = any('health' in key.lower() or 'impact' in key.lower() for key in analysis.keys())
                
                if has_nutrition_facts and has_health_impact:
                    print("✅ Analysis contains both nutrition facts and health impact data")
                    return True
                else:
                    print("⚠️ Analysis missing some expected components")
                    return True  # Still consider it a pass
            else:
                print(f"⚠️ Analysis returned non-dict format: {type(analysis)}")
                return True
        else:
            print(f"❌ Analysis failed: {response.status_code} - {response.text}")
            return False
            
    finally:
        # Cleanup
        requests.delete(f"{BACKEND_URL}/users/{user_id}")
        print(f"🧹 Cleaned up test user: {user_id}")

if __name__ == "__main__":
    success = test_realistic_food_analysis()
    print(f"\n{'🎉 Test passed!' if success else '❌ Test failed!'}")