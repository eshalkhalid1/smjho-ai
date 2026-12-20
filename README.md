# Samjho AI

**Complex text. Simple understanding.**

Paste a complicated notice (English or Urdu), choose English or Urdu for the answer, and Samjho AI gives you:

1. Simple Explanation
2. Short Summary
3. Important Information (deadlines, fees, eligibility, documents, conditions)
4. What Should I Do Next? (a checklist based only on your text)

Built with Python, Streamlit and the Google Gemini API.

## Folder structure

```
samjho-ai/
  app.py            the whole app
  requirements.txt  libraries to install
  .env.example      template for your API key
  .gitignore        keeps your key and junk out of GitHub
  README.md         this file
```

## Run on Windows (step by step)

1. Install Python 3.10 or newer from python.org. Tick **Add Python to PATH** during install.
2. Open the project folder in File Explorer, click the address bar, type `cmd` and press Enter.
3. Create a virtual environment:
   ```
   python -m venv .venv
   ```
4. Turn it on:
   ```
   .venv\Scripts\activate
   ```
   You should see `(.venv)` at the start of the line.
5. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
6. Create your key file:
   ```
   copy .env.example .env
   ```
   Open `.env` in Notepad and replace `your_gemini_api_key_here` with your real key
   (free at https://aistudio.google.com/apikey). Save the file.
7. Start the app:
   ```
   streamlit run app.py
   ```
   Your browser opens at http://localhost:8501.

To stop the app press `Ctrl + C` in the terminal. Next time you only need steps 4 and 7.

## Put it on GitHub

Install Git from git-scm.com, create an **empty** repository on github.com, then in the project folder:

```
git init
git add .
git commit -m "Samjho AI"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

Open the repo page and check that **`.env` is not there**. The `.gitignore` keeps it out.

## Deploy on Streamlit Community Cloud (free)

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **Create app** and choose your repository, branch `main`, main file `app.py`.
3. Click **Advanced settings**, open the **Secrets** box and paste this (use your real key inside the quotes):
   ```
   GEMINI_API_KEY = "your_real_key_here"
   ```
4. Click **Deploy**. Wait a few minutes. You get a public link.

To change the key later: open your app on Streamlit Cloud, click **Manage app > Settings > Secrets**, edit and save.

## Settings (optional)

- `GEMINI_MODEL` in `.env` (or Secrets) changes the Gemini model. Default: `gemini-3.5-flash`.

## Troubleshooting

- **"No Gemini API key found"**: `.env` is missing or the key line is empty (local), or Secrets is not set (Streamlit Cloud).
- **"Gemini rejected the API key"**: copy the key again from AI Studio, with no spaces or quotes in `.env`.
- **"Rate limit reached"**: wait a few seconds, then click Simplify again.
- **Urdu looks broken**: you need an internet connection so the Urdu font can load.

## Notes

- Input is limited to 6,000 characters.
- Samjho AI explains text only. It does not give legal or financial advice.
