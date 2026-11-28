# RAG Pipeline

1. Validate and hash uploads.
2. Extract PDF text page-by-page or scan plain text.
3. Split text into source-preserving chunks.
4. Filter chunks by the authenticated student's `user_id`.
5. Rank chunks by keyword overlap (hybrid/vector interfaces are production-ready extension points).
6. Return exact document filename and page citations.
7. Send only retrieved excerpts to Gemini.
8. Refuse to answer when no source evidence is found.
