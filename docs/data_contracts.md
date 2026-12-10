# Data contracts

## Document (table `documents`)

| field | notes |
|---|---|
| `document_id` | stable id from the manifest; never derived from vector-store ids |
| `source_uri`, `title`, `product`, `version`, `document_type`, `published_at`, `updated_at` | from manifest / parser |
| `content_hash` | `sha256:` of the source bytes; drives change detection |
| `status` | `active` or `deleted` (tombstone keeps id + `deleted_at` only; hash and title are cleared) |
| `access_groups` | JSON list; caller must share one group to see the document |
| `generation` | incremented on every successful update |
| `chunker_version`, `encoder_version`, `indexed_at` | reproducibility; a change to either version forces re-processing |

## Chunk (table `chunks`; vector id `<chunk_id>@g<generation>`)

```json
{
  "chunk_id": "r500-alarm-reference:alm-1007-crc-error-threshold-exceeded:chunk-000",
  "document_id": "r500-alarm-reference",
  "text": "ALM-1007 CRC Error Threshold Exceeded\nSeverity: minor. ...",
  "index_text": "NetEdge R500 Alarm Reference > Alarm Catalogue > ALM-1007 ...\n<text>",
  "section_path": ["Alarm Catalogue", "ALM-1007 CRC Error Threshold Exceeded"],
  "section_key": "r500-alarm-reference#alm-1007-crc-error-threshold-exceeded",
  "section_keys": ["r500-alarm-reference#alm-1007-crc-error-threshold-exceeded"],
  "page_number": 1,
  "char_start": 1210, "char_end": 1688,
  "source_uri": "sample_docs/r500-alarm-reference.pdf",
  "product": "netedge_r500", "version": "2.0", "document_type": "reference",
  "content_hash": "sha256:...", "chunker_version": "structure-v1",
  "generation": 1, "status": "active"
}
```

`char_start`/`char_end` index into the normalized document text, so
`text == normalized_text[char_start:char_end]` (asserted in tests). `index_text` adds title
and heading context for embedding and BM25; `text` is what users see. `section_keys` lists
every section a chunk substantially covers (a fixed window can straddle two).

## Golden query

See `data/README.md`.
