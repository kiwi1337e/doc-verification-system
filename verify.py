from hasher import generate_hash
from database import get_document

def verify_document(file_path, original_filename):
    new_hash    = generate_hash(file_path)
    doc         = get_document(original_filename)

    if doc is None:
        return "NOT_FOUND", "Document not registered in the system.", None

    stored_hash = doc[2]

    if new_hash == stored_hash:
        return "VERIFIED", "Document is authentic and unmodified!", doc
    else:
        return "TAMPERED", "Document has been tampered or modified!", doc