# Upload Your Script & Voiceover Here

Is folder (`inputs/`) mein apni files upload karein (GitHub website par **Add file -> Upload files** se ya drag-and-drop se):

1. **Script (.txt):** Koi bhi `.txt` file upload karein (jaise `script.txt`) — **Note:** `README.md` ignore hota hai, sirf `.txt` file uthayi jati hai.
2. **Voiceover Audio:** Apni `.mp3`, `.wav`, ya `.m4a` audio file upload karein (jaise `voiceover.mp3`).
   - *Agar file 25 MB se badi ho:* Google Drive par **Anyone with the link** karke link ko Workflow ke `voice_url` mein paste kar dein!

Phir GitHub -> **Actions** -> **Step 2 - Title + Script + Voiceover Se 2D Video Banayein** -> **Run workflow** chalayein:
- `title`: Apna video title likhein
- `script_mode`: `upload_inputs_txt` (ya `download_script_url` agar Drive link dein)
- `voice_mode`: `uploaded_in_inputs` (ya `download_from_url` agar Drive link dein)
- `cut_pace_seconds`: `3.5` (har 3.5 second mein naya 2D visual/chart cut aayega)
