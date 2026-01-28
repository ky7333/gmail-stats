#!/usr/bin/env python3
"""
Main script to scrape Gmail emails and store them in PostgreSQL database.
"""
import sys
import time
from typing import Optional

from gmail_scraper import GmailScraper
from db_connection import DatabaseConnection


def scrape_emails(query: str = '', max_emails: Optional[int] = None, batch_size: int = 100):
    """
    Scrape emails from Gmail and store in database.

    Args:
        query: Gmail search query (e.g., 'in:inbox', 'after:2024/01/01')
        max_emails: Maximum number of emails to scrape (None for all)
        batch_size: Number of emails to process before committing to database
    """
    print("=" * 60)
    print("Gmail Email Scraper")
    print("=" * 60)

    # Initialize Gmail scraper
    print("\n[1/4] Authenticating with Gmail...")
    scraper = GmailScraper()

    # Get profile info
    profile = scraper.get_profile()
    if profile:
        print(f"Connected to: {profile.get('emailAddress', 'Unknown')}")
        print(f"Total messages in mailbox: {profile.get('messagesTotal', 'Unknown')}")

    # Initialize database connection
    print("\n[2/4] Connecting to database...")
    db = DatabaseConnection()
    db.connect()

    # Get existing emails count
    existing_count = db.get_email_count()
    print(f"Emails already in database: {existing_count}")

    # Get existing message IDs to avoid duplicates
    print("Loading existing message IDs...")
    existing_ids = db.get_existing_message_ids()
    print(f"Loaded {len(existing_ids)} existing message IDs")

    # List all message IDs
    print(f"\n[3/4] Fetching message IDs from Gmail...")
    if query:
        print(f"Using query: {query}")
    message_ids = scraper.list_messages(query=query, max_results=max_emails)

    if not message_ids:
        print("No messages found!")
        db.disconnect()
        return

    print(f"Found {len(message_ids)} messages to process")

    # Filter out already processed messages
    new_message_ids = [mid for mid in message_ids if mid not in existing_ids]
    print(f"New messages to process: {len(new_message_ids)}")

    # Check for deleted emails (in database but not in Gmail)
    gmail_ids_set = set(message_ids)
    deleted_ids = existing_ids - gmail_ids_set

    if deleted_ids:
        print(f"\n⚠️  Found {len(deleted_ids)} emails deleted from Gmail")
        print("These emails exist in the database but not in Gmail anymore")

        # Mark or remove deleted emails
        deleted_count = db.mark_emails_as_deleted(list(deleted_ids))
        print(f"✓ Marked {deleted_count} emails as deleted in database")

    if not new_message_ids:
        if deleted_ids:
            print("\nSync complete - no new emails, but deleted emails were updated")
        else:
            print("All messages are already in the database!")
        db.disconnect()
        return

    # Fetch and store emails
    print(f"\n[4/4] Scraping and storing emails...")
    print(f"Processing in batches of {batch_size}")

    processed = 0
    errors = 0
    start_time = time.time()

    try:
        for i, message_id in enumerate(new_message_ids, 1):
            try:
                # Fetch message
                email_data = scraper.get_message(message_id)

                if not email_data:
                    errors += 1
                    continue

                # Store in database
                recipients = email_data.pop('recipients', [])
                attachments = email_data.pop('attachments', [])

                email_id = db.insert_email(email_data)

                if email_id:
                    # Store recipients and attachments
                    db.insert_recipients(email_id, recipients)
                    db.insert_attachments(email_id, attachments)

                processed += 1

                # Commit in batches
                if processed % batch_size == 0:
                    db.commit()
                    elapsed = time.time() - start_time
                    rate = processed / elapsed
                    remaining = len(new_message_ids) - i
                    eta = remaining / rate if rate > 0 else 0

                    print(f"Progress: {i}/{len(new_message_ids)} "
                          f"({100*i/len(new_message_ids):.1f}%) | "
                          f"Rate: {rate:.1f} emails/sec | "
                          f"ETA: {eta/60:.1f} min")

            except Exception as e:
                print(f"Error processing message {message_id}: {e}")
                errors += 1
                continue

        # Final commit
        db.commit()

    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Committing processed emails...")
        db.commit()
    except Exception as e:
        print(f"\nFatal error: {e}")
        db.rollback()
        raise
    finally:
        db.disconnect()

    # Print summary
    elapsed = time.time() - start_time
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total messages processed: {processed}")
    print(f"Errors: {errors}")
    print(f"Time elapsed: {elapsed/60:.1f} minutes")
    print(f"Average rate: {processed/elapsed:.1f} emails/second")
    print(f"Total emails in database: {existing_count + processed}")
    print("=" * 60)


def print_stats():
    """Print statistics about emails in the database."""
    print("=" * 60)
    print("Email Statistics")
    print("=" * 60)

    db = DatabaseConnection()
    db.connect()

    try:
        # Total emails
        total = db.get_email_count()
        print(f"\nTotal emails: {total}")

        # Top senders
        print("\n--- Top 10 Senders ---")
        results = db.execute_query("""
            SELECT sender_email, email_count, 
                   ROUND(total_size_bytes / 1024.0 / 1024.0, 2) as size_mb
            FROM email_stats
            LIMIT 10
        """)
        for sender, count, size in results:
            print(f"  {sender}: {count} emails, {size} MB")

        # Unread count
        results = db.execute_query("SELECT COUNT(*) FROM emails WHERE is_read = FALSE")
        unread = results[0][0] if results else 0
        print(f"\nUnread emails: {unread}")

        # Total size
        results = db.execute_query("SELECT SUM(size_bytes) FROM emails")
        total_size = results[0][0] if results and results[0][0] else 0
        print(f"Total mailbox size: {total_size / 1024 / 1024 / 1024:.2f} GB")

        # Emails with attachments
        results = db.execute_query("""
            SELECT COUNT(*) FROM emails WHERE has_attachments = TRUE
        """)
        with_attachments = results[0][0] if results else 0
        print(f"Emails with attachments: {with_attachments}")

    finally:
        db.disconnect()

    print("=" * 60)


def purge_deleted(days: int = 30, confirm: bool = False):
    """
    Permanently delete emails marked as deleted from the database.

    Args:
        days: Only purge emails deleted more than this many days ago
        confirm: If True, skip confirmation prompt
    """
    print("=" * 60)
    print("Purge Deleted Emails")
    print("=" * 60)

    db = DatabaseConnection()
    db.connect()

    try:
        # Get count first
        deleted_count = db.get_deleted_email_count()

        if deleted_count == 0:
            print("\nNo deleted emails to purge.")
            return

        print(f"\nFound {deleted_count} deleted emails in database")
        print(f"Will purge emails deleted more than {days} days ago")

        if not confirm:
            response = input("\nAre you sure you want to permanently delete these? (yes/no): ")
            if response.lower() not in ['yes', 'y']:
                print("Cancelled.")
                return

        # Purge emails
        purged = db.purge_deleted_emails(days)
        db.commit()

        print(f"\n✓ Permanently deleted {purged} emails from database")

        remaining = db.get_deleted_email_count()
        if remaining > 0:
            print(f"  {remaining} deleted emails remain (deleted less than {days} days ago)")

    finally:
        db.disconnect()

    print("=" * 60)


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python main.py scrape [query] [max_emails]")
        print("  python main.py stats")
        print("  python main.py purge [days]")
        print("\nExamples:")
        print("  python main.py scrape")
        print("  python main.py scrape 'in:inbox' 1000")
        print("  python main.py scrape 'from:example@gmail.com'")
        print("  python main.py scrape 'after:2024/01/01'")
        print("  python main.py stats")
        print("  python main.py purge 30    # Purge emails deleted >30 days ago")
        sys.exit(1)

    command = sys.argv[1]

    if command == 'scrape':
        query = sys.argv[2] if len(sys.argv) > 2 else ''
        max_emails = int(sys.argv[3]) if len(sys.argv) > 3 else None
        scrape_emails(query=query, max_emails=max_emails)
    elif command == 'stats':
        print_stats()
    elif command == 'purge':
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
        purge_deleted(days=days)
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == '__main__':
    main()
