"""
MBOX parser for Gmail data extraction.

Extracts metadata only, discards email bodies and attachments.
"""

import mailbox
import email
from datetime import datetime
from typing import Iterator, Optional
from dataclasses import dataclass, field

try:
    from .privacy import hash_identifier, tokenize_subject, redact_email_body
except ImportError:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from privacy import hash_identifier, tokenize_subject, redact_email_body


@dataclass
class EmailMetadata:
    """Metadata extracted from an email (body discarded)."""
    message_id: str
    timestamp: datetime
    direction: str  # 'sent' or 'received'
    from_hash: str
    to_hashes: list[str]
    cc_hashes: list[str]
    subject_tokens: list[str]
    thread_id: Optional[str]
    labels: list[str]
    attachment_count: int
    attachment_types: list[str]
    attachment_sizes: list[int]
    has_attachments: bool


def parse_mbox_file(filepath: str) -> Iterator[EmailMetadata]:
    """
    Parse an MBOX file and yield email metadata.
    
    Args:
        filepath: Path to the MBOX file
    
    Yields:
        EmailMetadata objects (bodies are discarded)
    """
    mbox = mailbox.mbox(filepath)
    
    for msg in mbox:
        try:
            metadata = extract_email_metadata(msg)
            if metadata:
                yield metadata
        except Exception as e:
            # Log error but continue processing
            print(f"Error parsing email: {e}")
            continue
    
    mbox.close()


def extract_email_metadata(msg: email.message.Message) -> Optional[EmailMetadata]:
    """
    Extract metadata from an email message.
    
    Args:
        msg: Email message object
    
    Returns:
        EmailMetadata or None if extraction fails
    """
    try:
        # Get message ID
        message_id = msg.get('Message-ID', '')
        if not message_id:
            message_id = f"unknown-{id(msg)}"
        
        # Hash the message ID for privacy
        message_id_hash = hash_identifier(message_id)
        
        # Get timestamp
        date_str = msg.get('Date', '')
        timestamp = parse_email_date(date_str) or datetime.utcnow()
        
        # Determine direction (simplified - in production would check Sent folder)
        direction = 'received'  # Default, would be determined by folder in production
        
        # Parse From header
        from_header = msg.get('From', '')
        from_hash = hash_identifier(from_header) if from_header else 'unknown'
        
        # Parse To header
        to_header = msg.get('To', '')
        to_hashes = []
        if to_header:
            for addr in to_header.split(','):
                addr = addr.strip()
                if addr:
                    to_hashes.append(hash_identifier(addr))
        
        # Parse CC header
        cc_header = msg.get('Cc', '')
        cc_hashes = []
        if cc_header:
            for addr in cc_header.split(','):
                addr = addr.strip()
                if addr:
                    cc_hashes.append(hash_identifier(addr))
        
        # Parse subject (tokenize only, discard full text)
        subject = msg.get('Subject', '')
        subject_tokens = tokenize_subject(subject)
        
        # Get thread ID (In-Reply-To or References)
        thread_id = msg.get('In-Reply-To') or msg.get('References')
        if thread_id:
            thread_id = hash_identifier(thread_id)
        
        # Get labels/folders (from X-Gmail-Labels or folder context)
        labels = []
        gmail_labels = msg.get('X-Gmail-Labels', '')
        if gmail_labels:
            labels = [l.strip() for l in gmail_labels.split(',')]
        
        # Count attachments (metadata only, discard content)
        attachment_count = 0
        attachment_types = []
        attachment_sizes = []
        
        for part in msg.walk():
            if part.get_content_disposition() == 'attachment':
                attachment_count += 1
                content_type = part.get_content_type()
                attachment_types.append(content_type)
                
                # Get size if available
                payload = part.get_payload()
                if payload:
                    try:
                        size = len(payload) if isinstance(payload, bytes) else len(str(payload))
                        attachment_sizes.append(size)
                    except:
                        attachment_sizes.append(0)
        
        # CRITICAL: Discard email body
        # The body is never extracted or stored
        body = msg.get_payload()
        redact_email_body(str(body) if body else "")
        
        return EmailMetadata(
            message_id=message_id_hash,
            timestamp=timestamp,
            direction=direction,
            from_hash=from_hash,
            to_hashes=to_hashes,
            cc_hashes=cc_hashes,
            subject_tokens=subject_tokens,
            thread_id=thread_id,
            labels=labels,
            attachment_count=attachment_count,
            attachment_types=attachment_types,
            attachment_sizes=attachment_sizes,
            has_attachments=attachment_count > 0
        )
    
    except Exception as e:
        print(f"Error extracting email metadata: {e}")
        return None


def parse_email_date(date_str: str) -> Optional[datetime]:
    """
    Parse email date string to datetime.
    
    Args:
        date_str: Date string from email header
    
    Returns:
        datetime object or None if parsing fails
    """
    if not date_str:
        return None
    
    try:
        # Try standard email date format
        return email.utils.parsedate_to_datetime(date_str)
    except:
        pass
    
    try:
        # Try alternative formats
        for fmt in [
            '%a, %d %b %Y %H:%M:%S %z',
            '%a, %d %b %Y %H:%M:%S',
            '%d %b %Y %H:%M:%S %z',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
        ]:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue
    except:
        pass
    
    return None
