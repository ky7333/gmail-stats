"""Gmail scraper module to fetch emails using Gmail API."""
import os
import base64
import re
from typing import Dict, List, Optional, Any
from email.utils import parsedate_to_datetime, parseaddr

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


class GmailScraper:
    """Handle Gmail API interactions and email scraping."""

    def __init__(self):
        """Initialize Gmail API service."""
        self.service = None
        self.authenticate()

    def authenticate(self):
        """Authenticate with Gmail API using OAuth 2.0."""
        creds = None
        credentials_file = os.getenv('GMAIL_CREDENTIALS_FILE', 'credentials.json')

        # The file token.json stores the user's access and refresh tokens
        if os.path.exists('token.json'):
            creds = Credentials.from_authorized_user_file('token.json', SCOPES)

        # If there are no (valid) credentials available, let the user log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(credentials_file):
                    raise FileNotFoundError(
                        f"Credentials file '{credentials_file}' not found. "
                        "Please download it from Google Cloud Console."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    credentials_file, SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Save the credentials for the next run
            with open('token.json', 'w') as token:
                token.write(creds.to_json())

        self.service = build('gmail', 'v1', credentials=creds)
        print("Successfully authenticated with Gmail API")

    def list_messages(self, query: str = '', max_results: int = None) -> List[str]:
        """
        List message IDs from Gmail.

        Args:
            query: Gmail search query (e.g., 'in:inbox', 'from:example@gmail.com')
            max_results: Maximum number of messages to retrieve

        Returns:
            List of message IDs
        """
        try:
            message_ids = []
            request = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=500
            )

            while request is not None:
                response = request.execute()
                messages = response.get('messages', [])
                message_ids.extend([msg['id'] for msg in messages])

                if max_results and len(message_ids) >= max_results:
                    message_ids = message_ids[:max_results]
                    break

                request = self.service.users().messages().list_next(
                    request, response
                )

            print(f"Found {len(message_ids)} messages")
            return message_ids
        except HttpError as error:
            print(f"An error occurred: {error}")
            return []

    def get_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a single email message with full details.

        Args:
            message_id: Gmail message ID

        Returns:
            Parsed email data dictionary
        """
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()

            return self.parse_message(message)
        except HttpError as error:
            print(f"An error occurred fetching message {message_id}: {error}")
            return None

    def parse_message(self, message: Dict) -> Dict[str, Any]:
        """
        Parse a Gmail message into a structured format.

        Args:
            message: Raw message from Gmail API

        Returns:
            Parsed email data dictionary
        """
        headers = {h['name'].lower(): h['value']
                   for h in message.get('payload', {}).get('headers', [])}

        # Parse sender
        sender_name, sender_email = parseaddr(headers.get('from', ''))

        # Parse primary recipient
        recipient_name, recipient_email = parseaddr(headers.get('to', ''))

        # Parse date
        date_str = headers.get('date', '')
        date_received = None
        if date_str:
            try:
                date_received = parsedate_to_datetime(date_str)
            except:
                pass

        # Get labels
        labels = message.get('labelIds', [])

        # Parse body
        body_plain, body_html = self.get_message_body(message.get('payload', {}))

        # Get attachments info
        attachments = self.get_attachments_info(message.get('payload', {}))

        # Parse all recipients
        recipients = self.parse_recipients(headers)

        return {
            'message_id': message['id'],
            'thread_id': message.get('threadId', ''),
            'subject': headers.get('subject', ''),
            'sender_email': sender_email.lower() if sender_email else '',
            'sender_name': sender_name,
            'recipient_email': recipient_email.lower() if recipient_email else '',
            'recipient_name': recipient_name,
            'date_received': date_received,
            'date_sent': date_received,  # Using same as received for now
            'body_plain': body_plain,
            'body_html': body_html,
            'snippet': message.get('snippet', ''),
            'labels': labels,
            'size_bytes': message.get('sizeEstimate', 0),
            'is_read': 'UNREAD' not in labels,
            'is_starred': 'STARRED' in labels,
            'is_important': 'IMPORTANT' in labels,
            'has_attachments': len(attachments) > 0,
            'attachments': attachments,
            'recipients': recipients
        }

    def get_message_body(self, payload: Dict) -> tuple:
        """
        Extract plain text and HTML body from message payload.

        Args:
            payload: Message payload from Gmail API

        Returns:
            Tuple of (plain_text, html_text)
        """
        plain_text = ''
        html_text = ''

        def extract_parts(parts):
            nonlocal plain_text, html_text
            for part in parts:
                mime_type = part.get('mimeType', '')
                body = part.get('body', {})
                data = body.get('data', '')

                if mime_type == 'text/plain' and data:
                    plain_text += base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                elif mime_type == 'text/html' and data:
                    html_text += base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')

                # Recursively handle multipart messages
                if 'parts' in part:
                    extract_parts(part['parts'])

        # Check if body is directly in payload
        if 'body' in payload and payload['body'].get('data'):
            mime_type = payload.get('mimeType', '')
            data = payload['body']['data']
            decoded = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
            if mime_type == 'text/plain':
                plain_text = decoded
            elif mime_type == 'text/html':
                html_text = decoded

        # Check for parts
        if 'parts' in payload:
            extract_parts(payload['parts'])

        return plain_text, html_text

    def get_attachments_info(self, payload: Dict) -> List[Dict[str, Any]]:
        """
        Extract attachment information from message payload.

        Args:
            payload: Message payload from Gmail API

        Returns:
            List of attachment info dictionaries
        """
        attachments = []

        def extract_attachments(parts):
            for part in parts:
                if part.get('filename'):
                    attachment_id = part.get('body', {}).get('attachmentId', '')
                    attachments.append({
                        'filename': part['filename'],
                        'mime_type': part.get('mimeType', ''),
                        'size': part.get('body', {}).get('size', 0),
                        'attachment_id': attachment_id
                    })

                if 'parts' in part:
                    extract_attachments(part['parts'])

        if 'parts' in payload:
            extract_attachments(payload['parts'])

        return attachments

    def parse_recipients(self, headers: Dict[str, str]) -> List[Dict[str, str]]:
        """
        Parse all recipients from email headers.

        Args:
            headers: Email headers dictionary

        Returns:
            List of recipient dictionaries with type, email, and name
        """
        recipients = []

        # Parse 'To' recipients
        to_header = headers.get('to', '')
        if to_header:
            for addr in self.parse_address_list(to_header):
                recipients.append({
                    'type': 'to',
                    'email': addr[1].lower() if addr[1] else '',
                    'name': addr[0]
                })

        # Parse 'Cc' recipients
        cc_header = headers.get('cc', '')
        if cc_header:
            for addr in self.parse_address_list(cc_header):
                recipients.append({
                    'type': 'cc',
                    'email': addr[1].lower() if addr[1] else '',
                    'name': addr[0]
                })

        # Parse 'Bcc' recipients (usually not present in received emails)
        bcc_header = headers.get('bcc', '')
        if bcc_header:
            for addr in self.parse_address_list(bcc_header):
                recipients.append({
                    'type': 'bcc',
                    'email': addr[1].lower() if addr[1] else '',
                    'name': addr[0]
                })

        return recipients

    def parse_address_list(self, address_string: str) -> List[tuple]:
        """
        Parse a comma-separated list of email addresses.

        Args:
            address_string: String containing email addresses

        Returns:
            List of (name, email) tuples
        """
        addresses = []
        # Split by comma, but be careful with commas in quoted names
        parts = re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', address_string)
        for part in parts:
            part = part.strip()
            if part:
                name, email = parseaddr(part)
                addresses.append((name, email))
        return addresses

    def get_profile(self) -> Dict[str, Any]:
        """Get the user's Gmail profile information."""
        try:
            profile = self.service.users().getProfile(userId='me').execute()
            return profile
        except HttpError as error:
            print(f"An error occurred: {error}")
            return {}
