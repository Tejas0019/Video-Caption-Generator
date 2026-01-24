# AI Caption Generator

An AI-powered web application that automatically generates and burns subtitles into videos using OpenAI's Whisper API and FFmpeg.

## ✨ Features

- **Automated Transcription**: Uses OpenAI's Whisper to accurately transcribe audio from video or audio files.
- **Dynamic Subtitle Generation**: 
  - **Standard**: Clean, readable SRT subtitles.
  - **Kinetic**: Centered, highlighted, and word-by-word synchronized subtitles for high engagement (perfect for Reels/Shorts).
- **Customizable Rendering**: Choose font sizes, colors, and fonts (e.g., Outfit) to match your brand.
- **Direct Video Burning**: One-click to burn subtitles directly into your video for a professional finish.

## 🛠️ Tech Stack

- **Frontend**: HTML5, Vanilla CSS3 (modern glassmorphism UI), JavaScript (ES6+).
- **Backend**: FastAPI (Python), Uvicorn.
- **AI/ML**: OpenAI Whisper API.
- **Media Processing**: FFmpeg (via `ffmpeg-python`).

## 🚀 Getting Started

### Prerequisites

- **Python 3.8+**
- **FFmpeg**: Required for audio extraction and video rendering.
  - MacOS: `brew install ffmpeg`
  - Windows: [Download from ffmpeg.org](https://ffmpeg.org/download.html)
- **OpenAI API Key**: Required for Whisper transcription.

### Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd caption-generator
   ```

2. **Backend Setup**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # MacOS/Linux
   # venv\Scripts\activate   # Windows
   pip install -r requirements.txt
   ```

3. **Environment Variables**:
   Create a `.env` file in the `backend/` directory:
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   ```

4. **FFmpeg Implementation**:
   Ensure `ffmpeg` is accessible in your system PATH, or placed within the `backend/` directory as a binary named `ffmpeg`.

### Running the Application

1. **Start the Backend**:
   ```bash
   cd backend
   python main.py
   ```
   The API will be available at `http://localhost:8000`.

2. **Access the Frontend**:
   Simply open `frontend/index.html` in any modern web browser, or access the root URL `http://localhost:8000/` if the backend is serving static files.

## 📁 Project Structure

```
caption-generator/
├── backend/
│   ├── main.py              # FastAPI application & endpoints
│   ├── whisper_service.py   # OpenAI Whisper integration
│   ├── subtitle_service.py  # SRT generation logic
│   ├── utils.py             # FFmpeg utility functions
│   ├── uploads/             # Temporary storage for processed files
│   └── .env                 # Environment secrets
├── frontend/
│   └── index.html           # Main UI and client-side logic
├── Dockerfile               # Containerization support
└── README.md                # This file
```

## 📝 License

This project is open-source and available under the MIT License.
