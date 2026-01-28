"""Database connection and operations module."""
import os
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv
from typing import Dict, List, Optional, Any

# Load environment variables
load_dotenv()


class DatabaseConnection:
    """Handle PostgreSQL database connections and operations."""

    def __init__(self):
        """Initialize database connection parameters from environment variables."""
        self.host = os.getenv('DB_HOST', 'localhost')
        self.port = os.getenv('DB_PORT', '5432')
        self.database = os.getenv('DB_NAME', 'gmail_stats')
        self.user = os.getenv('DB_USER', 'postgres')
        self.password = os.getenv('DB_PASSWORD')
        self.connection = None
        self.cursor = None

    def connect(self):
        """Establish database connection and initialize schema if needed."""
        try:
            self.connection = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            self.cursor = self.connection.cursor()
            print(f"Successfully connected to database: {self.database}")

            # Check if database is initialized, if not, initialize it
            if not self._is_database_initialized():
                print("Database not initialized. Running initialization script...")
                self._initialize_database()
                print("✓ Database initialized successfully")

        except psycopg2.Error as e:
            print(f"Error connecting to database: {e}")
            raise

    def _is_database_initialized(self) -> bool:
        """Check if the database tables exist."""
        try:
            self.cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'emails'
                );
            """)
            result = self.cursor.fetchone()
            return result[0] if result else False
        except psycopg2.Error:
            return False

    def _initialize_database(self):
        """Initialize database schema by running init_database.sql."""
        try:
            # Get the directory where this script is located
            script_dir = os.path.dirname(os.path.abspath(__file__))
            sql_file_path = os.path.join(script_dir, 'sql', 'init_database.sql')

            if not os.path.exists(sql_file_path):
                raise FileNotFoundError(
                    f"Cannot find init_database.sql at {sql_file_path}. "
                    "Please ensure the file exists in the sql/ directory."
                )

            # Read and execute the SQL file
            with open(sql_file_path, 'r') as f:
                sql_content = f.read()

            # Execute the SQL (psycopg2 can handle multiple statements)
            self.cursor.execute(sql_content)
            self.connection.commit()

        except Exception as e:
            self.connection.rollback()
            print(f"Error initializing database: {e}")
            raise

    def disconnect(self):
        """Close database connection."""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
            print("Database connection closed")

    def commit(self):
        """Commit current transaction."""
        if self.connection:
            self.connection.commit()

    def rollback(self):
        """Rollback current transaction."""
        if self.connection:
            self.connection.rollback()

    def insert_email(self, email_data: Dict[str, Any]) -> Optional[int]:
        """
        Insert an email into the database.

        Args:
            email_data: Dictionary containing email fields

        Returns:
            The id of the inserted email, or None if already exists
        """
        try:
            query = """
                INSERT INTO emails (
                    message_id, thread_id, subject, sender_email, sender_name,
                    recipient_email, recipient_name, date_received, date_sent,
                    body_plain, body_html, snippet, labels, size_bytes,
                    is_read, is_starred, is_important, has_attachments
                ) VALUES (
                    %(message_id)s, %(thread_id)s, %(subject)s, %(sender_email)s, %(sender_name)s,
                    %(recipient_email)s, %(recipient_name)s, %(date_received)s, %(date_sent)s,
                    %(body_plain)s, %(body_html)s, %(snippet)s, %(labels)s, %(size_bytes)s,
                    %(is_read)s, %(is_starred)s, %(is_important)s, %(has_attachments)s
                )
                ON CONFLICT (message_id) DO UPDATE SET
                    labels = EXCLUDED.labels,
                    is_read = EXCLUDED.is_read,
                    is_starred = EXCLUDED.is_starred,
                    is_important = EXCLUDED.is_important,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id;
            """
            self.cursor.execute(query, email_data)
            result = self.cursor.fetchone()
            return result[0] if result else None
        except psycopg2.Error as e:
            print(f"Error inserting email: {e}")
            self.rollback()
            raise

    def insert_recipients(self, email_id: int, recipients: List[Dict[str, str]]):
        """
        Insert email recipients into the database.

        Args:
            email_id: The email ID
            recipients: List of recipient dictionaries
        """
        if not recipients:
            return

        try:
            # Delete existing recipients for this email
            self.cursor.execute(
                "DELETE FROM email_recipients WHERE email_id = %s",
                (email_id,)
            )

            # Insert new recipients
            query = """
                INSERT INTO email_recipients (email_id, recipient_type, email_address, display_name)
                VALUES %s
            """
            values = [
                (email_id, r['type'], r['email'], r.get('name', ''))
                for r in recipients
            ]
            execute_values(self.cursor, query, values)
        except psycopg2.Error as e:
            print(f"Error inserting recipients: {e}")
            self.rollback()
            raise

    def insert_attachments(self, email_id: int, attachments: List[Dict[str, Any]]):
        """
        Insert email attachments into the database.

        Args:
            email_id: The email ID
            attachments: List of attachment dictionaries
        """
        if not attachments:
            return

        try:
            # Delete existing attachments for this email
            self.cursor.execute(
                "DELETE FROM attachments WHERE email_id = %s",
                (email_id,)
            )

            # Insert new attachments
            query = """
                INSERT INTO attachments (email_id, filename, mime_type, size_bytes, attachment_id)
                VALUES %s
            """
            values = [
                (email_id, a['filename'], a['mime_type'], a['size'], a['attachment_id'])
                for a in attachments
            ]
            execute_values(self.cursor, query, values)
        except psycopg2.Error as e:
            print(f"Error inserting attachments: {e}")
            self.rollback()
            raise

    def get_email_count(self) -> int:
        """Get the total number of emails in the database."""
        try:
            self.cursor.execute("SELECT COUNT(*) FROM emails")
            result = self.cursor.fetchone()
            return result[0] if result else 0
        except psycopg2.Error as e:
            print(f"Error getting email count: {e}")
            return 0

    def get_existing_message_ids(self) -> set:
        """Get all existing message IDs from the database."""
        try:
            self.cursor.execute("SELECT message_id FROM emails")
            return {row[0] for row in self.cursor.fetchall()}
        except psycopg2.Error as e:
            print(f"Error getting existing message IDs: {e}")
            return set()

    def execute_query(self, query: str, params: tuple = None):
        """Execute a custom query."""
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            return self.cursor.fetchall()
        except psycopg2.Error as e:
            print(f"Error executing query: {e}")
            raise

    def mark_emails_as_deleted(self, message_ids: list) -> int:
        """
        Mark emails as deleted in the database.

        Args:
            message_ids: List of Gmail message IDs that have been deleted

        Returns:
            Number of emails marked as deleted
        """
        if not message_ids:
            return 0

        try:
            # Update emails to mark as deleted
            query = """
                UPDATE emails 
                SET is_deleted = TRUE, 
                    deleted_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE message_id = ANY(%s) AND is_deleted = FALSE
            """
            self.cursor.execute(query, (message_ids,))
            count = self.cursor.rowcount
            return count
        except psycopg2.Error as e:
            print(f"Error marking emails as deleted: {e}")
            return 0

    def get_deleted_email_count(self) -> int:
        """Get the count of deleted emails in the database."""
        try:
            self.cursor.execute("SELECT COUNT(*) FROM emails WHERE is_deleted = TRUE")
            result = self.cursor.fetchone()
            return result[0] if result else 0
        except psycopg2.Error as e:
            print(f"Error getting deleted email count: {e}")
            return 0

    def purge_deleted_emails(self, older_than_days: int = 30) -> int:
        """
        Permanently delete emails marked as deleted from the database.

        Args:
            older_than_days: Only purge emails deleted more than this many days ago

        Returns:
            Number of emails permanently deleted
        """
        try:
            query = """
                DELETE FROM emails 
                WHERE is_deleted = TRUE 
                AND deleted_at < CURRENT_TIMESTAMP - INTERVAL '%s days'
            """
            self.cursor.execute(query, (older_than_days,))
            count = self.cursor.rowcount
            return count
        except psycopg2.Error as e:
            print(f"Error purging deleted emails: {e}")
            return 0
