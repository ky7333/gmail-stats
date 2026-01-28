# How to Get Gmail API Credentials

## Step-by-Step Guide

### 1. Go to Google Cloud Console
Visit: https://console.cloud.google.com/

### 2. Create a New Project (or select existing)
1. Click on the project dropdown at the top
2. Click "New Project"
3. Name it (e.g., "Gmail Stats")
4. Click "Create"

### 3. Enable Gmail API
1. In the left sidebar, go to "APIs & Services" > "Library"
2. Search for "Gmail API"
3. Click on "Gmail API"
4. Click "Enable"

### 4. Configure OAuth Consent Screen
1. Go to "APIs & Services" > "OAuth consent screen"
2. Choose "External" (unless you have Google Workspace)
3. Fill in the required fields:
   - App name: Gmail Stats
   - User support email: Your email
   - Developer contact: Your email
4. Click "Save and Continue"
5. On "Scopes" page, click "Save and Continue"
6. On "Test users" page, add your Gmail address
7. Click "Save and Continue"

### 5. Create OAuth 2.0 Credentials
1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth client ID"
3. Choose "Desktop app" as application type
4. Name it (e.g., "Gmail Stats Desktop")
5. Click "Create"

### 6. Download Credentials
1. A dialog will show your client ID and secret
2. Click "Download JSON"
3. Rename the downloaded file to `credentials.json`
4. Move it to your project root directory:
   ```
   gmail-stats/credentials.json
   ```

### 7. Test Your Setup
```bash
cd gmail-stats
source .venv/bin/activate
python main.py scrape 'in:inbox' 10
```

On first run:
- A browser window will open
- Sign in with your Gmail account
- Grant permissions
- The script will create `token.json` for future use

## Important Notes

### Scopes
The app uses `gmail.readonly` scope - it can only read emails, not modify or delete.

### Security
- Never share `credentials.json` or `token.json`
- These files are in `.gitignore` to prevent accidental commits
- The `.env` file with database credentials is also protected

### Publishing Status
Your app will be in "Testing" mode:
- Only works for test users you add
- Perfect for personal use
- No need to verify for personal projects

### Quota Limits
- Gmail API has generous quota limits
- 1 billion quota units per day
- Each message fetch costs ~5 units
- You can fetch ~200 million emails per day (way more than needed)

### Troubleshooting

**"Access blocked: This app's request is invalid"**
- Make sure OAuth consent screen is configured
- Add your email to test users

**"The OAuth client was not found"**
- Recreate the credentials
- Make sure you downloaded the correct JSON file

**"Invalid grant" error**
- Delete `token.json` and re-authenticate
- Make sure your system time is correct

**"API has not been used in project"**
- Wait a few minutes after enabling the API
- Try again

## Revoking Access

If you want to revoke access later:
1. Go to https://myaccount.google.com/permissions
2. Find "Gmail Stats" (or your app name)
3. Click "Remove access"
4. Delete `token.json` from your project

## Alternative: Service Account

For automated/server use, consider a service account:
1. Create service account in Google Cloud Console
2. Enable domain-wide delegation (requires Google Workspace)
3. Use service account credentials instead of OAuth

For personal use, OAuth (this guide) is simpler and recommended.

## Visual Guide

```
┌─────────────────────────────────────────────────────────────┐
│           Google Cloud Console                              │
│  https://console.cloud.google.com/                          │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  1. Create Project                                          │
│     • Name: Gmail Stats                                     │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  2. Enable Gmail API                                        │
│     APIs & Services → Library → Gmail API → Enable         │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  3. Configure OAuth Consent                                 │
│     APIs & Services → OAuth consent screen                  │
│     • External                                              │
│     • Fill app details                                      │
│     • Add test users                                        │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  4. Create Credentials                                      │
│     APIs & Services → Credentials → Create → OAuth 2.0      │
│     • Application type: Desktop app                         │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  5. Download JSON                                           │
│     • Download credentials                                  │
│     • Rename to credentials.json                            │
│     • Place in project root                                 │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  6. Run Script                                              │
│     python main.py scrape                                   │
│     • Browser opens for auth                                │
│     • Grant permissions                                     │
│     • token.json created                                    │
└─────────────────────────────────────────────────────────────┘
```

## Example credentials.json Structure

Your downloaded file will look like this (don't share real values):

```json
{
  "installed": {
    "client_id": "123456789-abcdefg.apps.googleusercontent.com",
    "project_id": "gmail-stats-123456",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
    "client_secret": "YOUR_CLIENT_SECRET",
    "redirect_uris": ["http://localhost"]
  }
}
```

## Need Help?

See the official guide:
https://developers.google.com/gmail/api/quickstart/python

Or open an issue in the project repository.
