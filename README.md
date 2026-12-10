# Auto 2D Finance Documentary Studio (Creator Voiceover + GitHub Actions)

Apni **asli voiceover** record karein, aur yeh GitHub Actions studio khud hi:
1. **Step 1 (`Title → 15-20m Script`):** Aapke brand aur channel style (**MagnatesMedia / How Money Works / Wendover**) ke mutabiq **15–20 minute** ki investigative script aur storyboard likh kar `inputs/script.txt` mein save karegi.
2. **Step 2 (`Apni Voice → 1080p 2D Video`):** Aapki uploaded voiceover (`inputs/voice.mp3` ya Google Drive link) ko clean + `-14 LUFS` master karke **Faster-Whisper** se har word ka timing nikalegi, **1080p (`1920×1080 @ 30fps`)** 2D SVG editorial scenes + animated charts + emerald highlighted captions + carved BGM + SFX banayegi, parallel servers par render karegi, aur **MP4 + 3 YouTube Thumbnails** download ke liye ready karegi!

---

## Sirf 1 Baar Setup (GitHub Repo & Key)
1. Apne GitHub par **New Repository** banayein aur **`github_auto_studio/`** folder ki saari files push/upload kar dein:
   ```bash
   cd "g:\tools\VIDEO EDITING 2\github_auto_studio"
   git init -b main
   git add .
   git commit -m "Initial Auto 2D Documentary Studio"
   git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPO>.git
   git push -u origin main
   ```
2. Repo **Settings → Secrets and variables → Actions** mein **`GEMINI_API_KEY`** secret add karein ([Google AI Studio](https://aistudio.google.com/apikey) se free key).

---

## Har Nayi Video Banane Ka Tareeqa

### Step 1: Script Banwayein
1. GitHub **Actions** tab → **"Step 1 - Script Likhein (Title to Script)"** → **Run workflow**.
2. Video Title likhein aur `15 / 17 / 19 min` select karke chala dein (~30 sec).
3. Script directly aapke repo ke `inputs/script.txt` mein save ho jayegi (ya Artifacts se download karke padh lein).

### Step 2: Apna Voiceover Upload Karein & Video Render Karein
1. Us script par apni voice record karein (`.mp3` `<= 25 MB` ya `.m4a` — agar `.wav` `25 MB` se badi ho to Google Drive par upload karke link copy karein).
2. Repo ke **`inputs/`** folder mein apni audio file upload karein (**Add file → Upload files**, e.g. `inputs/voice.mp3`) *(agar purani voice file pari ho to replace/delete kar dein)*.
3. **Actions** tab → **"Step 2 - Apni Voice Se 1080p 2D Video Banayein"** → **Run workflow**:
   - `voice_mode`: `uploaded_in_inputs` (ya badi file ke liye `download_from_url` aur `voice_url` mein Google Drive link paste karein!)
   - `resolution`: `1080p`
4. Complete hone par Artifacts → **`final-documentary-package`** ZIP download karein (**`documentary_1080p.mp4` + 3 Thumbnails + `captions.srt` + `youtube_metadata.txt`**)!
