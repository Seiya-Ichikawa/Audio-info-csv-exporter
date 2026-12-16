Audio metadata CSV extractor (Windows)
======================================
Japanese documentation: README.md
Requirements: Python 3.10+ (with the Windows py launcher)

1. Place these four files in the same folder:
   extract_audio_metadata.py
   run_audio_metadata.bat
   requirements_audio_metadata.txt
   README_audio_metadata.txt
2. Open PowerShell in that folder and run:
   py -3 -m pip install -r requirements_audio_metadata.txt
3. Double-click run_audio_metadata.bat.
4. Paste the full path to your locally cloned GitHub repository or audio folder.
   Example: C:\work\my-unity-project\Assets
5. Find the two CSVs in audio_metadata_output next to the script.

Alternatively, from PowerShell:
   py -3 .\extract_audio_metadata.py "C:\work\my-unity-project\Assets"

Output:
- audio_summary.csv: one row per file, with SHA-256, technical info, and common rights fields.
- audio_metadata_details.csv: one row per metadata tag, including uncommon tags.

Supported extensions: mp3, wav, ogg, flac, m4a, mp4, aac, aif, aiff, wma.
Actual metadata availability depends on the file and format.
An unrecognized file is still listed with a hash and an error.
No input file is modified. No network access or ffprobe required.
No automatic copyright/license verification is performed.
