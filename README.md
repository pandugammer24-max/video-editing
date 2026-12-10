# Auto 2D Finance Documentary Studio (GitHub Actions)

Sirf **Video Title** dalein — yeh GitHub Actions pipeline khud hi:
1. Aapke brand aur channel style (**MagnatesMedia / How Money Works / Wendover**) ke mutabiq **15–20 minute** ki investigative unit-economics **Script** likhegi (Free Google Gemini API se).
2. Realistic English **Voiceover (`Kokoro ONNX`)** generate karke dead pauses tighten karegi, loudness master (`-14 LUFS`) karegi, aur **Faster-Whisper** se word timestamps nikalegi.
3. Har chapter ke crisp **1080p (`1920×1080`) 2D Editorial SVG Scenes** (45-year-old owner avatar + business flows + animated data-viz cards + 1-line emerald highlighted captions + sidechain ducked BGM + SFX) banayegi.
4. **3 YouTube Thumbnails (`1280×720`, < 2 MB)** aur complete **`documentary_1080p.mp4` + `captions.srt` + `script.txt` + `youtube_metadata.txt`** download ke liye ready karegi.

---

## 3-Step Setup Guide (Sirf 1 Baar)

### Step 1: Nayi GitHub Repository Mein Files Upload Karein
1. Apne GitHub account par ek **New Repository** banayein (e.g. `money-mechanics-studio`).
   *(Note: Public repo par GitHub Actions standard Linux runners free unlimited chalte hain; Private repo par free monthly quota apply hota hai.)*
2. Is `github_auto_studio/` folder ki saari files (`assets/`, `brand/`, `sfx/`, `tools/`, `.github/`, `.gitignore`, `README.md`) us repo mein push/upload karein:
   ```bash
   cd "g:\tools\VIDEO EDITING 2\github_auto_studio"
   git init -b main
   git add .
   git commit -m "Initial Auto 2D Documentary Studio setup"
   git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPO>.git
   git push -u origin main
   ```

### Step 2: Free `GEMINI_API_KEY` Add Karein
1. [Google AI Studio](https://aistudio.google.com/apikey) se apni free **Gemini API Key** banayein.
2. Apni GitHub repository kholein: **Settings → Secrets and variables → Actions → New repository secret**.
3. Exact Name rakhein: **`GEMINI_API_KEY`** aur apni key paste karke save karein.

### Step 3: Sirf Title Dal Kar Video Banayein!
1. GitHub repository mein **Actions** tab kholein.
2. Left side par **Auto 2D Finance Documentary Studio** select karein.
3. **Run workflow** button par click karein:
   - **Title:** koi bhi topic likhein (e.g., `Why 78% of Restaurants Fail in Year One`)
   - **Target Length:** `15`, `17`, ya `19` minutes
   - **Resolution:** `1080p` (default) ya `720p`
   - **Voice:** `bm_george` (documentary British male, ya `am_adam` / `af_heart`)
4. **Run workflow** dabayein — saare chapters **parallel GitHub servers** par render ho kar merge honge!
5. Run green hone par page ke neeche **Artifacts → `final-documentary-package`** se ZIP download karein (`documentary_1080p.mp4` + 3 thumbnails + `captions.srt` + `youtube_metadata.txt`).
