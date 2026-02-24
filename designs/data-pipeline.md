# Google Takeout Data Processing Pipeline

**Version:** 1.0  
**Created:** 2026-02-23  
**Purpose:** Extract behavioral patterns from Google Takeout data while preserving privacy

---

## 1. Data Extraction Strategy

### 1.1 Gmail (`Takeout/Mail/*.mbox`)

**Format:** MBOX (RFC 4155)

**Extraction Strategy:**
```
├── Parse MBOX using mailbox parser (Python: mailbox module)
├── Extract per-email metadata:
│   ├── Timestamp (sent/received)
│   ├── Direction (sent/received)
│   ├── Participant count (To, CC, BCC)
│   ├── Subject line (tokenized, no storage of full text)
│   ├── Thread ID (for conversation mapping)
│   ├── Label/folder classification
│   └── Attachment metadata (count, types, sizes — NOT content)
├── Compute behavioral features:
│   ├── Response latency (time between received → sent)
│   ├── Email volume by hour/day/week
│   ├── Recipient network graph (frequency-weighted)
│   ├── Sentiment indicators (emoji count, exclamation marks, caps ratio)
│   └── Thread depth distribution
└── Discard: Full email body, attachment contents, PII in headers
```

**Key Metrics:**
- Communication rhythm (active hours, burst patterns)
- Network centrality (who you communicate with most)
- Response patterns (quick replies vs. delayed)
- Topic clusters (from subject line tokens only)

---

### 1.2 Google Chat / RCS Messages (`Takeout/Chat/*.json`)

**Format:** JSON (event-based export)

**Extraction Strategy:**
```
├── Parse JSON event streams
├── Extract per-message metadata:
│   ├── Timestamp
│   ├── Conversation ID (hashed)
│   ├── Message type (text, image, link, reaction)
│   ├── Sender identifier (self vs. other — anonymized)
│   └── Message length (character count)
├── Compute behavioral features:
│   ├── Messaging frequency by time block
│   ├── Conversation initiator ratio
│   ├── Message length distribution
│   ├── Media sharing frequency
│   ├── Reaction usage patterns
│   └── Conversation duration/depth
└── Discard: Message content, contact names, group names
```

**Key Metrics:**
- Real-time communication patterns
- Social engagement intensity
- Media vs. text preference
- Conversation persistence

---

### 1.3 YouTube History (`Takeout/YouTube/watch-history.json`, `comments-history.json`)

**Format:** JSON

**Extraction Strategy:**
```
├── Parse watch history:
│   ├── Video ID (hashed)
│   ├── Timestamp
│   ├── Video duration
│   ├── Channel ID (hashed)
│   └── Title tokens (keyword extraction only)
├── Parse comments:
│   ├── Timestamp
│   ├── Video ID (hashed)
│   ├── Comment length
│   └── Interaction count (likes, replies — if available)
├── Compute behavioral features:
│   ├── Viewing sessions (clustered by time proximity)
│   ├── Session duration distribution
│   ├── Content category preferences (from title tokens)
│   ├── Binge patterns (consecutive watches)
│   ├── Time-of-day viewing preferences
│   ├── Comment engagement rate
│   └── Channel loyalty (repeat views)
└── Discard: Full video titles, comment text, search queries within YouTube
```

**Key Metrics:**
- Content consumption rhythm
- Attention span patterns
- Interest evolution over time
- Passive vs. active engagement ratio

---

### 1.4 Google Search History (`Takeout/My Activity/Search/*.json`)

**Format:** JSON (My Activity format)

**Extraction Strategy:**
```
├── Parse activity JSON
├── Extract per-search metadata:
│   ├── Timestamp
│   ├── Query category (inferred from URL params)
│   ├── Search type (web, images, maps, shopping)
│   ├── Device type (from user agent if available)
│   └── Click-through indicator (if result clicked)
├── Compute behavioral features:
│   ├── Search frequency by hour/day
│   ├── Query complexity (word count, question markers)
│   ├── Topic clusters (from URL domain patterns)
│   ├── Research sessions (clustered searches)
│   ├── Impulse vs. planned searches (time pattern)
│   └── Device usage patterns
└── Discard: Actual search queries, visited URLs, personal results
```

**Key Metrics:**
- Information-seeking patterns
- Curiosity cycles
- Decision-making rhythm
- Multi-device behavior

---

### 1.5 Location History (`Takeout/Location History/Records.json`)

**Format:** JSON (Semantic History Export)

**Extraction Strategy:**
```
├── Parse location records
├── Extract per-record metadata:
│   ├── Timestamp
│   ├── Coordinates (fuzzed to ~100m grid)
│   ├── Accuracy radius
│   ├── Activity type (if provided: walking, driving, etc.)
│   └── Place ID (hashed, if available)
├── Compute behavioral features:
│   ├── Home/work location clusters (most frequent night/day)
│   ├── Routine routes (frequent coordinate sequences)
│   ├── Travel radius distribution
│   ├── Time-at-location patterns
│   ├── Mobility rhythm (active hours, stillness periods)
│   ├── Novel location rate (new places per week)
│   └── Transportation mode distribution
└── Discard: Precise coordinates (fuzz only), place names, address details
```

**Key Metrics:**
- Spatial routine strength
- Mobility patterns
- Environment exploration rate
- Commute consistency

---

## 2. Privacy-First Storage Approach

### 2.1 What NOT to Store (Redacted at Ingestion)

| Data Type | Action | Rationale |
|-----------|--------|-----------|
| Email bodies | ❌ Discard | Contains sensitive personal communication |
| Email attachments | ❌ Discard | May contain confidential documents |
| Contact names/emails | ❌ Hash + salt | Prevents identity linkage |
| Message content (Chat/RCS) | ❌ Discard | Private conversations |
| Search query text | ❌ Discard | Reveals thoughts, intentions, health info |
| Full URLs visited | ❌ Discard | Browsing history is highly sensitive |
| YouTube comment text | ❌ Discard | Public but personally attributable |
| Precise GPS coordinates | ⚠️ Fuzz to 100m grid | Prevents exact location tracking |
| Place names/addresses | ❌ Discard | Reveals home, work, sensitive locations |
| Video titles (full) | ⚠️ Tokenize only | Prevents content reconstruction |
| Channel names | ❌ Hash only | Prevents interest profiling by name |

### 2.2 What TO Store (Behavioral Signatures Only)

| Data Type | Storage Format | Purpose |
|-----------|---------------|---------|
| Timestamps | ISO 8601 UTC | Temporal pattern analysis |
| Event counts | Integer | Frequency analysis |
| Duration metrics | Seconds/minutes | Attention/engagement measurement |
| Category labels | Enumerated strings | Behavioral classification |
| Hashed IDs | SHA-256 + salt | Relationship mapping without identity |
| Fuzzed coordinates | Grid cell ID | Spatial patterns without precision |
| Computed features | Float arrays | ML-ready behavioral vectors |
| Session metadata | Structured JSON | Context for pattern interpretation |

### 2.3 Encryption & Access Control

```
├── At-rest encryption: AES-256-GCM
├── Key management: Separate from data store
├── Access logging: All reads/writes audited
├── Data retention: Configurable TTL (default: 90 days)
├── Export capability: User can delete all data instantly
└── Processing isolation: Pipeline runs in sandboxed environment
```

---

## 3. JSON Schema for Behavioral Signatures

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "behavioral-signature-v1",
  "title": "Behavioral Signature",
  "description": "Privacy-preserving behavioral pattern extracted from Google Takeout data",
  "type": "object",
  "required": ["signature_id", "source_type", "timestamp_range", "features"],
  "properties": {
    "signature_id": {
      "type": "string",
      "format": "uuid",
      "description": "Unique identifier for this signature"
    },
    "source_type": {
      "type": "string",
      "enum": ["gmail", "chat", "youtube_watch", "youtube_comment", "search", "location"],
      "description": "Origin data source"
    },
    "timestamp_range": {
      "type": "object",
      "required": ["start", "end"],
      "properties": {
        "start": { "type": "string", "format": "date-time" },
        "end": { "type": "string", "format": "date-time" }
      }
    },
    "features": {
      "type": "object",
      "properties": {
        "temporal": {
          "type": "object",
          "description": "Time-based patterns",
          "properties": {
            "active_hours": {
              "type": "array",
              "items": { "type": "integer", "minimum": 0, "maximum": 23 },
              "description": "Hours of day with activity (0-23)"
            },
            "peak_hour": { "type": "integer", "minimum": 0, "maximum": 23 },
            "weekend_ratio": { "type": "number", "minimum": 0, "maximum": 1 },
            "session_count": { "type": "integer", "minimum": 0 },
            "avg_session_duration_sec": { "type": "number", "minimum": 0 },
            "burst_events": { "type": "integer", "minimum": 0, "description": "High-frequency activity clusters" }
          }
        },
        "frequency": {
          "type": "object",
          "description": "Rate and volume metrics",
          "properties": {
            "events_per_day_avg": { "type": "number", "minimum": 0 },
            "events_per_day_stddev": { "type": "number", "minimum": 0 },
            "trend_direction": { "type": "string", "enum": ["increasing", "stable", "decreasing"] },
            "volatility_score": { "type": "number", "minimum": 0, "maximum": 1 }
          }
        },
        "interaction": {
          "type": "object",
          "description": "Social/engagement patterns",
          "properties": {
            "unique_contacts": { "type": "integer", "minimum": 0 },
            "reciprocity_ratio": { "type": "number", "minimum": 0, "maximum": 1, "description": "Response rate to incoming" },
            "initiation_ratio": { "type": "number", "minimum": 0, "maximum": 1, "description": "Fraction of interactions initiated by user" },
            "avg_response_latency_sec": { "type": "number", "minimum": 0 },
            "network_centrality": { "type": "number", "minimum": 0, "maximum": 1 }
          }
        },
        "content": {
          "type": "object",
          "description": "Content-related patterns (no actual content stored)",
          "properties": {
            "avg_length_chars": { "type": "number", "minimum": 0 },
            "media_ratio": { "type": "number", "minimum": 0, "maximum": 1, "description": "Fraction with attachments/media" },
            "topic_cluster_count": { "type": "integer", "minimum": 0 },
            "topic_entropy": { "type": "number", "minimum": 0, "description": "Diversity of topics" }
          }
        },
        "spatial": {
          "type": "object",
          "description": "Location patterns (location source only)",
          "properties": {
            "unique_locations": { "type": "integer", "minimum": 0 },
            "home_confidence": { "type": "number", "minimum": 0, "maximum": 1 },
            "work_confidence": { "type": "number", "minimum": 0, "maximum": 1 },
            "avg_daily_radius_km": { "type": "number", "minimum": 0 },
            "routine_strength": { "type": "number", "minimum": 0, "maximum": 1 },
            "novel_location_rate": { "type": "number", "minimum": 0, "description": "New locations per week" }
          }
        },
        "device": {
          "type": "object",
          "description": "Device usage patterns",
          "properties": {
            "device_types": {
              "type": "array",
              "items": { "type": "string", "enum": ["mobile", "desktop", "tablet", "unknown"] }
            },
            "primary_device": { "type": "string" },
            "multi_device_ratio": { "type": "number", "minimum": 0, "maximum": 1 }
          }
        }
      }
    },
    "confidence_scores": {
      "type": "object",
      "description": "Data quality and inference confidence",
      "properties": {
        "data_completeness": { "type": "number", "minimum": 0, "maximum": 1 },
        "pattern_strength": { "type": "number", "minimum": 0, "maximum": 1 },
        "sample_size": { "type": "integer", "minimum": 0 }
      }
    },
    "metadata": {
      "type": "object",
      "properties": {
        "processing_version": { "type": "string" },
        "created_at": { "type": "string", "format": "date-time" },
        "expires_at": { "type": "string", "format": "date-time" }
      }
    }
  }
}
```

---

## 4. Pipeline Diagram

### ASCII Art Version

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         GOOGLE TAKEOUT DATA PIPELINE                            │
└─────────────────────────────────────────────────────────────────────────────────┘

                                    ┌──────────────┐
                                    │   TAKEOUT    │
                                    │   ARCHIVE    │
                                    │   (.zip)     │
                                    └──────┬───────┘
                                           │
                                           ▼
                              ┌────────────────────────┐
                              │   EXTRACTION LAYER     │
                              │  - Unpack archive      │
                              │  - Validate structure  │
                              │  - Route by source     │
                              └───────────┬────────────┘
                                          │
         ┌────────────────┬───────────────┼───────────────┬────────────────┐
         │                │               │               │                │
         ▼                ▼               ▼               ▼                ▼
  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐
  │   GMAIL    │  │    CHAT    │  │  YOUTUBE   │  │   SEARCH   │  │ LOCATION   │
  │   *.mbox   │  │   *.json   │  │   *.json   │  │   *.json   │  │   *.json   │
  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘
        │               │               │               │               │
        ▼               ▼               ▼               ▼               ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                        PARSING & NORMALIZATION                          │
  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
  │  │ MBOX Parser │  │ JSON Stream │  │ Activity    │  │ Geo JSON    │    │
  │  │             │  │ Parser      │  │ Parser      │  │ Parser      │    │
  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘    │
  └─────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                      PRIVACY FILTER (CRITICAL)                          │
  │  ┌──────────────────────────────────────────────────────────────────┐  │
  │  │  REDACT:                                                         │  │
  │  │  • Email bodies          • Message content    • Search queries   │  │
  │  │  • Attachment contents   • Contact names      • Full URLs        │  │
  │  │  • Comment text          • Place names        • Precise GPS      │  │
  │  │  • Video titles (full)   • Channel names      • Addresses        │  │
  │  └──────────────────────────────────────────────────────────────────┘  │
  │  ┌──────────────────────────────────────────────────────────────────┐  │
  │  │  PRESERVE:                                                       │  │
  │  │  • Timestamps            • Event counts       • Fuzzed coords    │  │
  │  │  • Hashed IDs            • Duration metrics   • Category labels  │  │
  │  │  • Token keywords        • Frequency data     • Session metadata │  │
  │  └──────────────────────────────────────────────────────────────────┘  │
  └─────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                      FEATURE EXTRACTION ENGINE                          │
  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                 │
  │  │  Temporal    │  │  Frequency   │  │  Interaction │                 │
  │  │  Patterns    │  │  Analysis    │  │  Graph       │                 │
  │  └──────────────┘  └──────────────┘  └──────────────┘                 │
  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                 │
  │  │  Spatial     │  │  Content     │  │  Device      │                 │
  │  │  Clustering  │  │  Analysis    │  │  Patterns    │                 │
  │  └──────────────┘  └──────────────┘  └──────────────┘                 │
  └─────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                      BEHAVIORAL SIGNATURE BUILDER                       │
  │  • Aggregate features into signature object                             │
  │  • Compute confidence scores                                            │
  │  • Attach metadata (version, timestamps)                                │
  │  • Validate against JSON schema                                         │
  └─────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                         STORAGE LAYER                                   │
  │  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐     │
  │  │  Encrypted      │    │  Index          │    │  Audit          │     │
  │  │  Document Store │    │  (for queries)  │    │  Log            │     │
  │  │  (signatures)   │    │                 │    │                 │     │
  │  └─────────────────┘    └─────────────────┘    └─────────────────┘     │
  └─────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
                          ┌─────────────────┐
                          │  ANALYSIS &     │
                          │  INSIGHTS       │
                          │  (Downstream)   │
                          └─────────────────┘
```

### Mermaid Version

```mermaid
flowchart TD
    subgraph Input["INPUT LAYER"]
        A[Google Takeout Archive<br/>.zip]
    end

    subgraph Extraction["EXTRACTION LAYER"]
        B[Archive Extraction<br/>- Unpack<br/>- Validate<br/>- Route]
    end

    subgraph Sources["DATA SOURCES"]
        C1[Gmail<br/>.mbox]
        C2[Chat/RCS<br/>.json]
        C3[YouTube<br/>.json]
        C4[Search<br/>.json]
        C5[Location<br/>.json]
    end

    subgraph Parsing["PARSING & NORMALIZATION"]
        D1[MBOX Parser]
        D2[JSON Stream Parser]
        D3[Activity Parser]
        D4[Geo JSON Parser]
    end

    subgraph Privacy["PRIVACY FILTER ⚠️"]
        E[Redaction Engine<br/>• Remove PII<br/>• Hash identifiers<br/>• Fuzz coordinates<br/>• Tokenize text]
    end

    subgraph Features["FEATURE EXTRACTION"]
        F1[Temporal Patterns]
        F2[Frequency Analysis]
        F3[Interaction Graph]
        F4[Spatial Clustering]
        F5[Content Analysis]
        F6[Device Patterns]
    end

    subgraph Signature["SIGNATURE BUILDING"]
        G[Behavioral Signature<br/>Builder<br/>• Aggregate features<br/>• Compute confidence<br/>• Schema validation]
    end

    subgraph Storage["STORAGE LAYER 🔒"]
        H1[Encrypted<br/>Document Store]
        H2[Query Index]
        H3[Audit Log]
    end

    subgraph Output["OUTPUT"]
        I[Analysis & Insights]
    end

    A --> B
    B --> C1 & C2 & C3 & C4 & C5
    C1 --> D1
    C2 & C3 & C4 --> D2 & D3
    C5 --> D4
    D1 & D2 & D3 & D4 --> E
    E --> F1 & F2 & F3 & F4 & F5 & F6
    F1 & F2 & F3 & F4 & F5 & F6 --> G
    G --> H1 & H2 & H3
    H1 --> I

    style Privacy fill:#ffcccc,stroke:#ff0000,stroke-width:2px
    style Storage fill:#ccffcc,stroke:#00aa00,stroke-width:2px
    style E fill:#ffcccc,stroke:#ff0000,stroke-width:2px
```

---

## 5. Implementation Notes

### 5.1 Processing Order

1. **Extract** → Unpack Takeout archive to temporary isolated directory
2. **Validate** → Check expected file structure, report missing components
3. **Parse** → Convert each source to normalized intermediate format
4. **Filter** → Apply privacy redaction (immutable operation)
5. **Feature** → Compute behavioral metrics from filtered data
6. **Build** → Assemble signatures with metadata
7. **Store** → Encrypt and persist to document store
8. **Cleanup** → Securely delete all intermediate/raw data

### 5.2 Error Handling

- **Missing files:** Log warning, continue with available sources
- **Parse failures:** Skip corrupted records, log with sample hash
- **Schema violations:** Reject signature, log for debugging
- **Storage failures:** Retry with backoff, alert on persistent failure

### 5.3 Performance Considerations

- Process sources in parallel where possible
- Stream large files (MBOX) instead of loading into memory
- Batch database writes for efficiency
- Implement checkpointing for resumable processing

### 5.4 Security Checklist

- [ ] All temporary files in encrypted volume
- [ ] Raw data deleted immediately after processing
- [ ] Encryption keys never logged or transmitted
- [ ] Audit log immutable and append-only
- [ ] No network access during processing (air-gapped option)
- [ ] Memory cleared after sensitive operations

---

## 6. Appendix: Example Behavioral Signature

```json
{
  "signature_id": "550e8400-e29b-41d4-a716-446655440000",
  "source_type": "gmail",
  "timestamp_range": {
    "start": "2025-01-01T00:00:00Z",
    "end": "2025-12-31T23:59:59Z"
  },
  "features": {
    "temporal": {
      "active_hours": [8, 9, 10, 11, 14, 15, 16, 17],
      "peak_hour": 10,
      "weekend_ratio": 0.12,
      "session_count": 847,
      "avg_session_duration_sec": 342.5,
      "burst_events": 23
    },
    "frequency": {
      "events_per_day_avg": 2.32,
      "events_per_day_stddev": 1.87,
      "trend_direction": "stable",
      "volatility_score": 0.34
    },
    "interaction": {
      "unique_contacts": 156,
      "reciprocity_ratio": 0.78,
      "initiation_ratio": 0.45,
      "avg_response_latency_sec": 3847.2,
      "network_centrality": 0.62
    },
    "content": {
      "avg_length_chars": 847.3,
      "media_ratio": 0.23,
      "topic_cluster_count": 12,
      "topic_entropy": 2.87
    }
  },
  "confidence_scores": {
    "data_completeness": 0.94,
    "pattern_strength": 0.81,
    "sample_size": 847
  },
  "metadata": {
    "processing_version": "1.0.0",
    "created_at": "2026-02-23T01:06:00Z",
    "expires_at": "2026-05-24T01:06:00Z"
  }
}
```

---

**End of Document**
