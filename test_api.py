"""
Test suite for PDF QA API
Run with: pytest test_api.py -v
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint returns basic info."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data


def test_health_endpoint():
    """Test health check endpoint."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "version" in data
    assert "ollama_available" in data
    assert "vector_db_available" in data


def test_upload_endpoint_no_file():
    """Test upload endpoint with no file."""
    response = client.post("/api/v1/upload")
    assert response.status_code == 422  # Validation error


def test_upload_endpoint_invalid_file():
    """Test upload endpoint with non-PDF file."""
    files = {"file": ("test.txt", b"test content", "text/plain")}
    response = client.post("/api/v1/upload", files=files)
    assert response.status_code == 400
    assert "PDF" in response.json()["detail"]


def test_query_endpoint_no_body():
    """Test query endpoint without request body."""
    response = client.post("/api/v1/query")
    assert response.status_code == 422


def test_query_endpoint_empty_question():
    """Test query endpoint with empty question."""
    response = client.post(
        "/api/v1/query",
        json={"question": ""}
    )
    assert response.status_code == 422


def test_query_endpoint_valid_request():
    """Test query endpoint with valid request."""
    response = client.post(
        "/api/v1/query",
        json={
            "question": "What is AI?",
            "top_k": 3
        }
    )
    # Will return 200 but may have no context if no documents uploaded
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "context" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
