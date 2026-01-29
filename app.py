import os
import json
import google.generativeai as genai
from flask import Flask, render_template, request, url_for
from werkzeug.utils import secure_filename

# ==============================================================================
# CONFIGURATION
# ==============================================================================
API_KEY = "AIzaSyCTVYJLr10q0paQKS9b7V7JWn4dzVcbolM"  # <-- Replace with your valid API key
genai.configure(api_key=API_KEY)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max size

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# ==============================================================================
# AI ENGINE (Gemini)
# ==============================================================================
def analyze_prescription_full(img_path):
    """
    Sends image to Gemini and returns medicine info as JSON.
    """
    try:
        # Upload image
        sample_file = genai.upload_file(path=img_path, display_name="Prescription")

        # Select model
        model = genai.GenerativeModel('gemini-flash-latest')

        # Prompt
        prompt = """
        You are an expert AI Pharmacist assistant for the Indian market. 
        Analyze this image of a medical prescription or medicine strip.
        Identify every medicine found in the image.
        For EACH medicine, retrieve the following details from your internal database:
        1. name: The clear name of the medicine.
        2. price: Estimated market price in INR.
        3. safety: Key safety warnings.
        4. substitute: A cheaper generic alternative (name + price).
        Return the result strictly as a valid JSON list of objects. Do not add extra text.
        """

        # Generate response
        response = model.generate_content([sample_file, prompt])
        text_out = response.text.strip()

        # Debug: print raw AI output
        print("=== Gemini raw output ===")
        print(text_out)

        # Clean markdown/code fences if present
        if text_out.startswith("```"):
            text_out = text_out.strip("```").strip()
        if text_out.startswith("json"):
            text_out = text_out[4:].strip()

        # Parse JSON
        data = json.loads(text_out)
        return data

    except Exception as e:
        print(f"❌ Gemini Error: {e}")
        return []

# ==============================================================================
# SERVER ROUTES
# ==============================================================================
@app.route('/', methods=['GET', 'POST'])
def index():
    results = []
    img_url = None

    if request.method == 'POST':
        file = request.files.get('file')
        if file and file.filename:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

            # Make URL accessible to browser
            img_url = url_for('static', filename=filename)

            # Get AI results
            results = analyze_prescription_full(filepath)

    return render_template('index.html', results=results, img_url=img_url)

# ==============================================================================
# RUN SERVER
# ==============================================================================
if __name__ == '__main__':
    app.run(debug=True, port=5000)
