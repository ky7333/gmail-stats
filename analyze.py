#!/usr/bin/env python3
"""
Analysis helper script to run common queries and export results.
"""
import csv
from datetime import datetime
from db_connection import DatabaseConnection


def export_to_csv(filename: str, headers: list, data: list):
    """Export query results to CSV file."""
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(data)
    print(f"✓ Exported to {filename}")


def analyze_storage():
    """Analyze storage usage."""
    print("\n" + "=" * 70)
    print("STORAGE ANALYSIS")
    print("=" * 70)

    db = DatabaseConnection()
    db.connect()

    try:
        # Total storage
        print("\n--- Total Storage ---")
        results = db.execute_query("""
            SELECT 
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as total_gb,
                COUNT(*) as total_emails
            FROM emails
        """)
        if results:
            total_gb, total_emails = results[0]
            print(f"Total emails: {total_emails:,}")
            print(f"Total storage: {total_gb} GB")

        # Top storage users
        print("\n--- Top 20 Senders by Storage ---")
        results = db.execute_query("""
            SELECT 
                sender_email,
                COUNT(*) as email_count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb
            FROM emails
            GROUP BY sender_email
            ORDER BY SUM(size_bytes) DESC
            LIMIT 20
        """)
        for sender, count, size_mb in results:
            print(f"  {sender[:50]:50} | {count:5} emails | {size_mb:8.2f} MB")

        # Export full list
        export_results = db.execute_query("""
            SELECT 
                sender_email,
                COUNT(*) as email_count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb,
                MIN(date_received) as first_email,
                MAX(date_received) as last_email
            FROM emails
            GROUP BY sender_email
            ORDER BY SUM(size_bytes) DESC
        """)
        export_to_csv(
            'storage_by_sender.csv',
            ['sender_email', 'email_count', 'total_mb', 'first_email', 'last_email'],
            export_results
        )

    finally:
        db.disconnect()


def analyze_cleanup_candidates():
    """Find emails that are good candidates for deletion."""
    print("\n" + "=" * 70)
    print("CLEANUP CANDIDATES")
    print("=" * 70)

    db = DatabaseConnection()
    db.connect()

    try:
        # Old unread emails
        print("\n--- Old Unread Emails (1+ year) ---")
        results = db.execute_query("""
            SELECT 
                COUNT(*) as count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as total_gb
            FROM emails
            WHERE is_read = FALSE 
              AND date_received < NOW() - INTERVAL '1 year'
        """)
        if results:
            count, total_gb = results[0]
            print(f"Count: {count:,} emails")
            print(f"Storage: {total_gb} GB")

        # Old promotional
        print("\n--- Old Promotional Emails (6+ months) ---")
        results = db.execute_query("""
            SELECT 
                COUNT(*) as count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as total_gb
            FROM emails
            WHERE 'CATEGORY_PROMOTIONS' = ANY(labels)
              AND date_received < NOW() - INTERVAL '6 months'
        """)
        if results:
            count, total_gb = results[0]
            print(f"Count: {count:,} emails")
            print(f"Storage: {total_gb} GB")

        # Automated senders
        print("\n--- Top 20 Automated Senders (noreply, notifications, etc.) ---")
        results = db.execute_query("""
            SELECT 
                sender_email,
                COUNT(*) as count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb
            FROM emails
            WHERE sender_email LIKE '%noreply%'
               OR sender_email LIKE '%no-reply%'
               OR sender_email LIKE '%notification%'
               OR sender_email LIKE '%newsletter%'
            GROUP BY sender_email
            ORDER BY COUNT(*) DESC
            LIMIT 20
        """)
        for sender, count, size_mb in results:
            print(f"  {sender[:50]:50} | {count:5} emails | {size_mb:8.2f} MB")

        # Export automated senders
        export_results = db.execute_query("""
            SELECT 
                sender_email,
                COUNT(*) as count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb,
                MIN(date_received) as first_email,
                MAX(date_received) as last_email
            FROM emails
            WHERE sender_email LIKE '%noreply%'
               OR sender_email LIKE '%no-reply%'
               OR sender_email LIKE '%notification%'
               OR sender_email LIKE '%newsletter%'
            GROUP BY sender_email
            ORDER BY COUNT(*) DESC
        """)
        export_to_csv(
            'automated_senders.csv',
            ['sender_email', 'count', 'total_mb', 'first_email', 'last_email'],
            export_results
        )

        # Large old emails with attachments
        print("\n--- Large Emails with Attachments (6+ months, 5+ MB) ---")
        results = db.execute_query("""
            SELECT COUNT(*), ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2)
            FROM emails
            WHERE has_attachments = TRUE
              AND size_bytes > 5 * 1024 * 1024
              AND date_received < NOW() - INTERVAL '6 months'
        """)
        if results:
            count, total_gb = results[0]
            print(f"Count: {count:,} emails")
            print(f"Storage: {total_gb} GB")

        # Export large emails
        export_results = db.execute_query("""
            SELECT 
                subject,
                sender_email,
                date_received,
                ROUND(size_bytes::numeric / 1024 / 1024, 2) as size_mb,
                message_id
            FROM emails
            WHERE has_attachments = TRUE
              AND size_bytes > 5 * 1024 * 1024
              AND date_received < NOW() - INTERVAL '6 months'
            ORDER BY size_bytes DESC
        """)
        export_to_csv(
            'large_emails_with_attachments.csv',
            ['subject', 'sender_email', 'date_received', 'size_mb', 'message_id'],
            export_results
        )

    finally:
        db.disconnect()


def analyze_attachments():
    """Analyze attachment storage."""
    print("\n" + "=" * 70)
    print("ATTACHMENT ANALYSIS")
    print("=" * 70)

    db = DatabaseConnection()
    db.connect()

    try:
        # Total attachments
        print("\n--- Attachment Statistics ---")
        results = db.execute_query("""
            SELECT 
                COUNT(*) as count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as total_gb
            FROM attachments
        """)
        if results:
            count, total_gb = results[0]
            print(f"Total attachments: {count:,}")
            print(f"Total storage: {total_gb} GB")

        # By file type
        print("\n--- Storage by File Type ---")
        results = db.execute_query("""
            SELECT 
                CASE 
                    WHEN mime_type LIKE 'image/%' THEN 'Images'
                    WHEN mime_type LIKE 'video/%' THEN 'Videos'
                    WHEN mime_type LIKE 'application/pdf%' THEN 'PDFs'
                    WHEN mime_type LIKE 'application/zip%' OR mime_type LIKE 'application/x-zip%' THEN 'Archives'
                    WHEN mime_type LIKE 'application/msword%' OR mime_type LIKE 'application/vnd.openxmlformats%' THEN 'Documents'
                    ELSE 'Other'
                END as file_type,
                COUNT(*) as count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb
            FROM attachments
            GROUP BY file_type
            ORDER BY SUM(size_bytes) DESC
        """)
        for file_type, count, size_mb in results:
            print(f"  {file_type:15} | {count:6} files | {size_mb:10.2f} MB")

        # Largest attachments
        print("\n--- Top 10 Largest Attachments ---")
        results = db.execute_query("""
            SELECT 
                a.filename,
                e.sender_email,
                ROUND(a.size_bytes::numeric / 1024 / 1024, 2) as size_mb
            FROM attachments a
            JOIN emails e ON a.email_id = e.id
            ORDER BY a.size_bytes DESC
            LIMIT 10
        """)
        for filename, sender, size_mb in results:
            print(f"  {filename[:40]:40} | {sender[:30]:30} | {size_mb:8.2f} MB")

    finally:
        db.disconnect()


def analyze_time_trends():
    """Analyze email trends over time."""
    print("\n" + "=" * 70)
    print("TIME-BASED ANALYSIS")
    print("=" * 70)

    db = DatabaseConnection()
    db.connect()

    try:
        # By year
        print("\n--- Emails by Year ---")
        results = db.execute_query("""
            SELECT 
                EXTRACT(YEAR FROM date_received) as year,
                COUNT(*) as email_count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024 / 1024, 2) as total_gb
            FROM emails
            WHERE date_received IS NOT NULL
            GROUP BY EXTRACT(YEAR FROM date_received)
            ORDER BY year DESC
        """)
        for year, count, size_gb in results:
            print(f"  {int(year):4} | {count:7,} emails | {size_gb:8.2f} GB")

        # Last 12 months
        print("\n--- Last 12 Months ---")
        results = db.execute_query("""
            SELECT 
                TO_CHAR(date_received, 'YYYY-MM') as month,
                COUNT(*) as email_count,
                ROUND(SUM(size_bytes)::numeric / 1024 / 1024, 2) as total_mb
            FROM emails
            WHERE date_received > NOW() - INTERVAL '12 months'
            GROUP BY TO_CHAR(date_received, 'YYYY-MM')
            ORDER BY month DESC
        """)
        for month, count, size_mb in results:
            print(f"  {month} | {count:5,} emails | {size_mb:8.2f} MB")

    finally:
        db.disconnect()


def main():
    """Run all analyses."""
    print("\n" + "=" * 70)
    print("GMAIL MAILBOX ANALYSIS")
    print("=" * 70)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    analyze_storage()
    analyze_cleanup_candidates()
    analyze_attachments()
    analyze_time_trends()

    print("\n" + "=" * 70)
    print("ANALYSIS COMPLETE")
    print("=" * 70)
    print("\nCSV files generated:")
    print("  - storage_by_sender.csv")
    print("  - automated_senders.csv")
    print("  - large_emails_with_attachments.csv")
    print("\nUse these files to identify emails for cleanup.")
    print("=" * 70 + "\n")


if __name__ == '__main__':
    main()
