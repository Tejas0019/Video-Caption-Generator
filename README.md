# 🎬 AI Caption Generator

Stop spending hours manually captioning videos. Let AI do the heavy lifting!

**AI Caption Generator** is a smart web app that automatically transcribes your videos and adds beautifully formatted subtitles—perfect for YouTube, TikTok, Instagram Reels, and more. Upload, process, download. That's it.

## ✨ What You Can Do

- 🎙️ **Automatic Transcription**: Upload any video or audio, and AI (powered by OpenAI Whisper) instantly transcribes it accurately
- 📝 **Two Subtitle Styles**:
  - **Standard Mode**: Classic, clean SRT subtitles for traditional players and editors
  - **Kinetic Mode**: Eye-catching centered subtitles with word-by-word sync (perfect for viral Reels and Shorts content)
- 🎨 **Make It Yours**: Customize font size, color, and typeface to match your brand vibe
- 🔥 **One-Click Burning**: Embed subtitles directly into your video file with no extra software needed

## 🛠️ How We Built It

- **Frontend**: Clean, modern web interface (HTML5, CSS3, JavaScript)—no bloat, just simplicity
- **Backend**: FastAPI (Python) for lightning-fast processing
- **AI Smarts**: OpenAI's Whisper API for accurate transcription
- **Media Magic**: FFmpeg to handle all your video editing needs

## 🚀 Get Started in 5 Minutes

### What You Need First

Before diving in, grab these essentials:

- **Python 3.8+** (the programming language that powers the app)
- **FFmpeg** (the tool that actually adds subtitles to videos)
  - **Mac**: `brew install ffmpeg`
  - **Windows**: [Download here](https://ffmpeg.org/download.html)
- **OpenAI API Key** (get one free at [platform.openai.com](https://platform.openai.com))—this powers the transcription magic

### Installation Steps

**Step 1: Get the code**
```bash
git clone <repository-url>
cd caption-generator
```

**Step 2: Set up the backend**
```bash
cd backend
python -m venv venv

# On Mac/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate

pip install -r requirements.txt
```

**Step 3: Add your OpenAI key**

Create a `.env` file in the `backend/` folder:
```env
OPENAI_API_KEY=your_actual_api_key_here
```

**Optional tweaks** (you can skip these for now):
```env
# Set language (e.g., en for English, hi for Hindi, es for Spanish)
WHISPER_LANGUAGE=en

# Use a local AI model instead of OpenAI (if you want to go offline later)
WHISPER_MODEL_PATH=small
```

**Step 4: Make sure FFmpeg can be found**

FFmpeg should be in your system PATH. If you placed it manually in the `backend/` folder, name it exactly `ffmpeg`.

### Launch the App

**Start the backend** (from the `backend/` folder):
```bash
python main.py
```
You'll see it running at `http://localhost:8000` ✅

**Open the frontend**

Just open `frontend/index.html` in your browser, or visit `http://localhost:8000/`—then upload a video and watch the magic happen!

---

## ⚡ Quick Manual Command Guide

Copy and paste these commands to get running instantly:

### **For Windows Users:**

```powershell
# 1. Navigate to project
cd caption-generator

# 2. Go to backend folder
cd backend

# 3. Create virtual environment
python -m venv venv

# 4. Activate virtual environment
venv\Scripts\activate

# 5. Install dependencies
pip install -r requirements.txt

# 6. Create .env file with your OpenAI API key
# (Create a new file called .env in the backend folder and add this line:)
# OPENAI_API_KEY=your_api_key_here

# 7. Start the server
python main.py

# 8. Open frontend in browser
# Just open: frontend/index.html
# Or visit: http://localhost:8000
```

### **For Mac/Linux Users:**

```bash
# 1. Navigate to project
cd caption-generator

# 2. Go to backend folder
cd backend

# 3. Create virtual environment
python3 -m venv venv

# 4. Activate virtual environment
source venv/bin/activate

# 5. Install dependencies
pip install -r requirements.txt

# 6. Create .env file with your OpenAI API key
echo "OPENAI_API_KEY=your_api_key_here" > .env

# 7. Start the server
python main.py

# 8. Open frontend in browser
# Just open: frontend/index.html
# Or visit: http://localhost:8000
```

### **Using Multiple Terminals (Recommended)**

If you want to see backend logs while using the frontend:

**Terminal 1 (Backend):**
```bash
cd caption-generator/backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
python main.py
```

**Terminal 2 (Access Frontend):**
```bash
# Simply open frontend/index.html in your browser
# Or if you have Python's http.server available:
cd caption-generator/frontend
python -m http.server 8001
# Then visit http://localhost:8001/index.html
```

### **Environment File Setup (.env)**

Create a `.env` file in the `backend/` folder:

```env
# Required
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx

# Optional (Language - defaults to 'en')
WHISPER_LANGUAGE=en

# Optional (Use local model instead of API)
WHISPER_MODEL_PATH=small
WHISPER_MODEL_LOCAL_ONLY=false
```

### **Quick Health Check**

After everything is running, test it:

✅ Backend running: Visit `http://localhost:8000/docs` (FastAPI auto-docs)
✅ Frontend loaded: Open `frontend/index.html` in browser
✅ Upload a test video and watch the magic! 🎬

## 📁 Project Folder Layout

```
caption-generator/
├── backend/                 # The brains of the operation
│   ├── main.py              # Runs the web server
│   ├── whisper_service.py   # Talks to OpenAI for transcription
│   ├── subtitle_service.py  # Creates subtitle files
│   ├── utils.py             # FFmpeg helpers for video processing
│   ├── uploads/             # Where your processed videos live
│   └── .env                 # Your secret API key (don't share!)
├── frontend/
│   └── index.html           # The beautiful UI you interact with
├── Dockerfile               # For Docker fans (containerize this!)
└── README.md                # This helpful guide
```

## 🆘 Troubleshooting

**"FFmpeg not found"**
- Make sure FFmpeg is installed and accessible in your system PATH. Check by running `ffmpeg -version` in your terminal.

**"Invalid API key"**
- Double-check your OpenAI API key in the `.env` file. No typos!

**"Upload fails or videos won't process"**
- Check that your video format is supported (MP4, MOV, WebM are good). The file size shouldn't exceed system limits.

**"Subtitles are misaligned"**
- This usually means the audio quality is poor. Try with a clearer audio source or enable `WHISPER_LANGUAGE` in `.env`.

## 💡 Tips & Tricks

- **Batch Processing?** Process multiple videos one after another—the app handles them sequentially
- **Want your own style?** Check `utils.py` to customize subtitle font, size, and position
- **Going Local?** Set `WHISPER_MODEL_PATH=small` in `.env` to use an offline AI model (no internet needed)

## 📖 Want to Contribute?

Found a bug? Have an awesome feature idea? Contributions are welcome!

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/YourFeature`)
3. Commit your changes (`git commit -m 'Add YourFeature'`)
4. Push to the branch (`git push origin feature/YourFeature`)
5. Open a Pull Request

## 📞 Need Help?

- Check the [Troubleshooting](#-troubleshooting) section above
- Review the code comments in `main.py` and `whisper_service.py`
- Open an issue on GitHub with your error message

This project is open-source and available under the MIT License.
