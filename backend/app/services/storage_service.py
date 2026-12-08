"""GridFS PDF and logo storage helpers."""

from io import BytesIO
from bson import ObjectId
from gridfs import AsyncGridFSBucket


async def upload_bytes(
    bucket: AsyncGridFSBucket,
    filename: str,
    data: bytes,
    metadata: dict | None = None,
) -> ObjectId:
    """Store binary data in MongoDB GridFS and return its ObjectId."""
    file_id = await bucket.upload_from_stream(
        filename,
        BytesIO(data),
        metadata=metadata or {},
    )
    return file_id


async def download_bytes(bucket: AsyncGridFSBucket, file_id: ObjectId) -> bytes:
    """Download binary data from MongoDB GridFS."""
    buf = BytesIO()
    await bucket.download_to_stream(file_id, buf)
    return buf.getvalue()


async def delete_file(bucket: AsyncGridFSBucket, file_id: ObjectId) -> None:
    """Delete a file from MongoDB GridFS if it exists."""
    try:
        await bucket.delete(file_id)
    except Exception:
        # Ignore if already removed by TTL/cleanup
        pass
