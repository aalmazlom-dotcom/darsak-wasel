from io import BytesIO

from flask import Response, request, send_file

from ..errors import ApiError
from ..models import StoredFile, db
from ..security import require
from ..services import can_read_file
from . import api

# The PDF gets its own strict policy; the browser's built-in viewer needs these few permissions.
PDF_POLICY = ("default-src 'none'; object-src 'self'; style-src 'unsafe-inline'; img-src 'self' data:; "
              "frame-ancestors 'none'")


@api.get("/files/<file_id>")
@require()
def get_file(file_id):
    """Open (default) or download (?download=1) a PDF. Range requests let a cut download resume."""
    stored = db.session.get(StoredFile, file_id) if len(file_id) == 36 else None
    if stored is None or not can_read_file(stored.id):
        raise ApiError("not_found", 404)
    if request.if_none_match.contains(stored.sha256):
        response = Response(status=304)
        response.set_etag(stored.sha256)
    else:
        response = send_file(BytesIO(stored.data), mimetype="application/pdf", download_name=stored.name,
                             as_attachment=request.args.get("download") == "1", etag=stored.sha256, conditional=True)
    response.headers["Cache-Control"] = "private, no-cache"  # permission is re-checked every time
    response.headers["Content-Security-Policy"] = PDF_POLICY
    return response
