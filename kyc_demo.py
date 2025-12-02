#!/usr/bin/env python3
"""
2FACE API KYC Demo Script

This script demonstrates a complete KYC (Know Your Customer) flow using the 2FACE API.
It showcases:
- Session management
- Document type validation (CEDULA)
- Document information extraction
- Face comparison against document
- Asynchronous job polling

Author: Senior Software Developer
Date: 2025-12-01
"""

import os
import sys
import time
import requests
import json
from typing import Dict, Optional, Tuple
from dotenv import load_dotenv
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class KYCAPIError(Exception):
    """Custom exception for KYC API errors"""
    pass


class KYCClient:
    """Client for interacting with the 2FACE API"""
    
    def __init__(self, api_url: str, api_key: str):
        """
        Initialize the KYC client
        
        Args:
            api_url: Base URL for the 2FACE API
            api_key: API key for authentication
        """
        self.api_url = api_url.rstrip('/')
        self.api_key = api_key
        self.session_id: Optional[str] = None
        self.log_job_results = os.getenv('LOG_JOB_RESULTS', 'false').lower() == 'true'
        
    def _handle_request_error(self, e: requests.exceptions.RequestException, context: str):
        """Helper to log detailed error information"""
        if isinstance(e, requests.exceptions.HTTPError) and e.response is not None:
            try:
                error_body = e.response.json()
                logger.error(f"❌ API Error ({e.response.status_code}): {json.dumps(error_body, indent=2)}")
            except ValueError:
                logger.error(f"❌ API Error ({e.response.status_code}): {e.response.text}")
        raise KYCAPIError(f"Failed to {context}: {str(e)}")
        
    def _get_auth_headers(self) -> Dict[str, str]:
        """
        Get authentication headers (API key OR session token)
        
        Returns:
            Authorization header with API key, or X-Tagshelf-Session header
        """
        if self.session_id:
            return {'X-Tagshelf-Session': self.session_id}
        else:
            return {'Authorization': self.api_key}
        
    def create_session(self, session_type: str = "SIGNUP") -> str:
        """
        Create a new session using API key authentication
        
        Args:
            session_type: SIGNUP or VALIDATION
            
        Returns:
            Session ID
        """
        logger.info(f"Creating session with type: {session_type}")
        
        url = f"{self.api_url}/session"
        headers = self._get_auth_headers()
        data = {"type": session_type}
        
        try:
            response = requests.post(url, headers=headers, data=data, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            # Session token is in the 'result' field
            session_id = result.get('result')
            
            if not session_id:
                raise KYCAPIError(f"Session token not found in response: {result}")
            
            self.session_id = session_id
            logger.info(f"✓ Session created successfully")
            return session_id
            
        except requests.exceptions.RequestException as e:
            self._handle_request_error(e, "create session")
    
    def close_session(self, status: str = "SUCCESS") -> Dict:
        """
        Close the current session using session token
        
        Args:
            status: SUCCESS or FAILED
            
        Returns:
            Response data
        """
        if not self.session_id:
            raise KYCAPIError("No active session to close")
        
        logger.info(f"Closing session {self.session_id} with status: {status}")
        
        url = f"{self.api_url}/session/close"
        headers = self._get_auth_headers()
        data = {"status": status}
        
        try:
            response = requests.post(url, headers=headers, data=data, timeout=30)
            response.raise_for_status()
            
            logger.info(f"✓ Session closed successfully")
            return response.json() if response.text else {}
            
        except requests.exceptions.RequestException as e:
            self._handle_request_error(e, "close session")
    
    def validate_document_type(
        self, 
        file_path: str, 
        document_type: str = "CEDULA",
        side: str = "FRONT"
    ) -> str:
        """
        Validate document type (async - returns job ID)
        
        Args:
            file_path: Path to document image
            document_type: CEDULA or PASSPORT
            side: FRONT or BACK
            
        Returns:
            Job ID for polling
        """
        if not self.session_id:
            raise KYCAPIError("No active session. Call create_session() first")
        
        logger.info(f"Validating document type: {document_type} ({side})")
        
        url = f"{self.api_url}/documents/validate-document-type"
        headers = self._get_auth_headers()
        
        try:
            with open(file_path, 'rb') as f:
                files = {'file': f}
                data = {
                    'documentType': document_type,
                    'side': side
                }
                
                response = requests.post(
                    url, 
                    headers=headers, 
                    files=files, 
                    data=data,
                    timeout=60
                )
                response.raise_for_status()
                
            result = response.json()
            job_id = result.get('result')
            
            if not job_id:
                raise KYCAPIError(f"Job ID not found in response: {result}")
            
            logger.info(f"✓ Document validation job created: {job_id}")
            return job_id
            
        except FileNotFoundError:
            raise KYCAPIError(f"Document file not found: {file_path}")
        except requests.exceptions.RequestException as e:
            self._handle_request_error(e, "validate document type")
    
    def fetch_document_data(
        self,
        file_path: str,
        document_type: str = "CEDULA",
        side: str = "FRONT"
    ) -> str:
        """
        Extract document information (async - returns job ID)
        
        Args:
            file_path: Path to document image
            document_type: CEDULA or PASSPORT
            side: FRONT or BACK
            
        Returns:
            Job ID for polling
        """
        if not self.session_id:
            raise KYCAPIError("No active session. Call create_session() first")
        
        logger.info(f"Fetching document data from {document_type} ({side})")
        
        url = f"{self.api_url}/documents/fetch-document-data"
        headers = self._get_auth_headers()
        
        try:
            with open(file_path, 'rb') as f:
                files = {'file': f}
                data = {
                    'documentType': document_type,
                    'side': side
                }
                
                response = requests.post(
                    url,
                    headers=headers,
                    files=files,
                    data=data,
                    timeout=60
                )
                response.raise_for_status()
                
            result = response.json()
            job_id = result.get('result')
            
            if not job_id:
                raise KYCAPIError(f"Job ID not found in response: {result}")
            
            logger.info(f"✓ Document data fetch job created: {job_id}")
            return job_id
            
        except FileNotFoundError:
            raise KYCAPIError(f"Document file not found: {file_path}")
        except requests.exceptions.RequestException as e:
            self._handle_request_error(e, "fetch document data")
    
    def compare_face_to_document(
        self,
        selfie_path: str,
        document_id: str
    ) -> str:
        """
        Compare selfie to document photo (async - returns job ID)
        
        Args:
            selfie_path: Path to selfie image
            document_id: Document ID from fetch_document_data
            
        Returns:
            Job ID for polling
        """
        if not self.session_id:
            raise KYCAPIError("No active session. Call create_session() first")
        
        logger.info(f"Comparing face to document ID: {document_id}")
        
        url = f"{self.api_url}/faces/compare-to-document"
        headers = self._get_auth_headers()
        
        try:
            with open(selfie_path, 'rb') as f:
                files = {'file': f}
                data = {'documentId': document_id}
                
                response = requests.post(
                    url,
                    headers=headers,
                    files=files,
                    data=data,
                    timeout=60
                )
                response.raise_for_status()
                
            result = response.json()
            job_id = result.get('result')
            
            if not job_id:
                raise KYCAPIError(f"Job ID not found in response: {result}")
            
            logger.info(f"✓ Face comparison job created: {job_id}")
            return job_id
            
        except FileNotFoundError:
            raise KYCAPIError(f"Selfie file not found: {selfie_path}")
        except requests.exceptions.RequestException as e:
            self._handle_request_error(e, "compare face to document")
    
    def poll_job_status(
        self,
        job_id: str,
        max_wait_seconds: int = 120,
        poll_interval: int = 2
    ) -> Dict:
        """
        Poll async job until completion
        
        Args:
            job_id: Job ID to poll
            max_wait_seconds: Timeout in seconds
            poll_interval: Seconds between polls
            
        Returns:
            Job result data
        """
        logger.info(f"Polling job {job_id} (max wait: {max_wait_seconds}s)")
        
        url = f"{self.api_url}/jobs/{job_id}"
        # Job polling always requires API key, not session token
        headers = {'Authorization': self.api_key}
        start_time = time.time()
        attempts = 0
        
        while True:
            attempts += 1
            elapsed = time.time() - start_time
            
            if elapsed > max_wait_seconds:
                raise KYCAPIError(
                    f"Job {job_id} timed out after {max_wait_seconds} seconds"
                )
            
            try:
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                
                response_data = response.json()
                job_result = response_data.get('result', {})
                
                # Status enum:
                # 0=Queued, 1=InProgress, 2=Succeded, 3=Failed, 4=Invalid
                status = job_result.get('status')
                
                logger.info(
                    f"  Poll #{attempts} ({elapsed:.1f}s): Status = {status}"
                )
                
                if status == 2:  # Succeded
                    logger.info(f"✓ Job completed successfully")
                    if self.log_job_results:
                        print(f"\n[DEBUG] Job {job_id} Result:\n{json.dumps(job_result, indent=2)}\n")
                    return job_result
                elif status in [3, 4]:  # Failed or Invalid
                    if self.log_job_results:
                        print(f"\n[DEBUG] Job {job_id} Failed Result:\n{json.dumps(job_result, indent=2)}\n")
                    error_msg = job_result.get('error', 'Unknown error')
                    raise KYCAPIError(f"Job {job_id} failed (Status {status}): {error_msg}")
                elif status in [0, 1]:  # Queued or InProgress
                    time.sleep(poll_interval)
                else:
                    logger.warning(f"Unknown job status: {status}")
                    time.sleep(poll_interval)
                    
            except requests.exceptions.RequestException as e:
                self._handle_request_error(e, "poll job status")


def run_kyc_flow(
    api_url: str,
    api_key: str,
    cedula_path: str,
    selfie_path: str
) -> Dict:
    """
    Execute the complete KYC flow
    
    Args:
        api_url: Base URL for the 2FACE API
        api_key: API key for authentication (required)
        cedula_path: Path to CEDULA image
        selfie_path: Path to selfie image
        
    Returns:
        Dictionary with all results
        
    Raises:
        KYCAPIError: If any step fails
    """
    logger.info("=" * 70)
    logger.info("Starting KYC Flow")
    logger.info("=" * 70)
    
    client = KYCClient(api_url, api_key)
    results = {}
    
    try:
        # Step 1: Create session
        logger.info("\n[Step 1/6] Creating session...")
        session_id = client.create_session("SIGNUP")
        results['session_id'] = session_id
        
        # Step 2: Validate document type
        logger.info("\n[Step 2/6] Validating document type...")
        validate_job_id = client.validate_document_type(cedula_path)
        
        logger.info("\n[Step 3/6] Polling document validation job...")
        validate_result = client.poll_job_status(validate_job_id)
        results['document_validation'] = validate_result
        
        # Step 4: Fetch document data
        logger.info("\n[Step 4/6] Fetching document information...")
        fetch_job_id = client.fetch_document_data(cedula_path)
        
        logger.info("\n[Step 5/6] Polling document data fetch job...")
        fetch_result = client.poll_job_status(fetch_job_id)
        results['document_data'] = fetch_result
        
        # Extract document ID from the result
        # Job result structure: {'status': 2, 'output': {...}, ...}
        document_info = fetch_result.get('output', {})
        document_id = (
            document_info.get('documentId') or 
            document_info.get('cedula') or
            document_info.get('id')
        )
        
        if not document_id:
            logger.warning(
                "Could not extract document ID from result. "
                "Using placeholder for face comparison."
            )
            document_id = "UNKNOWN"
        
        logger.info(f"  Extracted Document ID: {document_id}")
        
        # Step 6: Compare face to document
        logger.info("\n[Step 6/6] Comparing face to document...")
        compare_job_id = client.compare_face_to_document(selfie_path, document_id)
        
        logger.info("\n[Step 7/6] Polling face comparison job...")
        compare_result = client.poll_job_status(compare_job_id)
        results['face_comparison'] = compare_result
        
        # Display results summary
        logger.info("\n" + "=" * 70)
        logger.info("KYC Flow Completed Successfully!")
        logger.info("=" * 70)
        
        logger.info("\n📄 Document Validation Result:")
        logger.info(f"  {validate_result.get('output', {})}")
        
        logger.info("\n📋 Document Information:")
        logger.info(f"  {document_info}")
        
        logger.info("\n👤 Face Comparison Result:")
        comparison_output = compare_result.get('output')
        
        if isinstance(comparison_output, (int, float)):
            similarity = float(comparison_output)
            match = "YES" if similarity > 50 else "NO"  # 50% threshold
            logger.info(f"  Similarity Score: {similarity:.2f}%")
            logger.info(f"  Match (Estimated >50%): {match}")
        elif isinstance(comparison_output, dict):
            similarity = comparison_output.get('similarity', 'N/A')
            match = comparison_output.get('match', 'N/A')
            logger.info(f"  Similarity: {similarity}")
            logger.info(f"  Match: {match}")
        else:
            logger.info(f"  Raw Output: {comparison_output}")
            
        logger.info(f"  Full result: {comparison_output}")
        
        # Close session with success status
        logger.info("\n🔒 Closing session...")
        client.close_session("SUCCESS")
        
        return results
        
    except Exception as e:
        logger.error(f"\n❌ KYC Flow Failed: {str(e)}")
        
        # Close session with failed status if it was created
        if client.session_id:
            try:
                logger.info("Closing session with FAILED status...")
                client.close_session("FAILED")
            except Exception as close_error:
                logger.error(f"Failed to close session: {str(close_error)}")
        
        raise


def main():
    """Main entry point"""
    # Load environment variables
    load_dotenv()
    
    # Get configuration from environment
    api_url = os.getenv('TWOFACE_API_URL')
    api_key = os.getenv('TWOFACE_API_KEY')
    cedula_path = os.getenv('CEDULA_IMAGE_PATH')
    selfie_path = os.getenv('SELFIE_IMAGE_PATH')
    
    # Validate required configuration
    if not api_url:
        logger.error("Error: TWOFACE_API_URL environment variable not set")
        logger.info("Please create a .env file with the required variables.")
        logger.info("See .env.example for reference.")
        sys.exit(1)
    
    if not api_key:
        logger.error("Error: TWOFACE_API_KEY environment variable not set")
        logger.info("API key is required for authentication.")
        logger.info("You can create an API key via the company applications admin panel.")
        logger.info("See: https://2face.tagshelf.dev#authentication")
        sys.exit(1)
    
    if not cedula_path:
        logger.error("Error: CEDULA_IMAGE_PATH environment variable not set")
        sys.exit(1)
    
    if not selfie_path:
        logger.error("Error: SELFIE_IMAGE_PATH environment variable not set")
        sys.exit(1)
    
    # Validate files exist
    if not os.path.isfile(cedula_path):
        logger.error(f"Error: CEDULA image not found: {cedula_path}")
        sys.exit(1)
    
    if not os.path.isfile(selfie_path):
        logger.error(f"Error: Selfie image not found: {selfie_path}")
        sys.exit(1)
    
    logger.info("Configuration:")
    logger.info(f"  API URL: {api_url}")
    logger.info(f"  API Key: ***{api_key[-4:]}")
    logger.info(f"  CEDULA Image: {cedula_path}")
    logger.info(f"  Selfie Image: {selfie_path}")
    
    try:
        results = run_kyc_flow(api_url, api_key, cedula_path, selfie_path)
        logger.info("\n✅ KYC Demo completed successfully!")
        sys.exit(0)
    except KYCAPIError as e:
        logger.error(f"\n❌ KYC Demo failed: {str(e)}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
