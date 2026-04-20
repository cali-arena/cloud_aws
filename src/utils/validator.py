import sys
import boto3
import requests
from src.config import get_settings
from src.utils.logger import log, log_result

def validate_env_and_connectivity():
    log.info("Starting strict environment and connectivity validation...")
    settings = get_settings()
    
    # 1. .env Completeness
    required_vars = {
        "AWS_ACCESS_KEY_ID": settings.aws_access_key_id,
        "AWS_SECRET_ACCESS_KEY": settings.aws_secret_access_key,
        "AWS_DEFAULT_REGION": settings.aws_default_region,
        "S3_BUCKET_NAME": settings.s3_bucket_name,
        "ALPHA_VANTAGE_API_KEY": settings.alpha_vantage_api_key
    }
    
    missing = [k for k, v in required_vars.items() if not v]
    if missing:
        log_result(".env Completeness", False, f"Missing variables: {missing}")
        sys.exit(1)
    
    log_result(".env Completeness", True)

    # 2 & 3. AWS Credentials and S3 Access test
    s3_ok = False
    try:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_default_region
        )
        # Check bucket existence
        s3_client.head_bucket(Bucket=settings.s3_bucket_name)
        
        # Try to put and then get an object
        test_key = 'tmp/test_validation.txt'
        s3_client.put_object(Bucket=settings.s3_bucket_name, Key=test_key, Body=b'1')
        s3_client.get_object(Bucket=settings.s3_bucket_name, Key=test_key)
        s3_client.delete_object(Bucket=settings.s3_bucket_name, Key=test_key)
        s3_ok = True
        log_result("S3 Connectivity and Permissions", True)
    except Exception as e:
        log_result("S3 Connectivity and Permissions", False, str(e), warn=(settings.execution_mode == "LOCAL_FALLBACK"))
        
    if not s3_ok:
        if settings.execution_mode == "S3":
            log.error("S3 checks failed while EXECUTION_MODE=S3. Halting. Set EXECUTION_MODE=LOCAL_FALLBACK in .env to ignore.")
            sys.exit(1)
        else:
            log.warning("S3 checks failed, but EXECUTION_MODE=LOCAL_FALLBACK. Continuing with local storage only.")
            
    # 4. Alpha Vantage
    try:
        av_url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol=IBM&apikey={settings.alpha_vantage_api_key}"
        res = requests.get(av_url, timeout=10)
        res.raise_for_status()
        data = res.json()
        if "Information" in data and "rate limit" in data["Information"].lower():
            log_result("Alpha Vantage Connectivity", False, "Rate limit reached")
            sys.exit(1)
        elif "Error Message" in data:
            log_result("Alpha Vantage Connectivity", False, data["Error Message"])
            sys.exit(1)
        else:
            log_result("Alpha Vantage Connectivity", True)
    except Exception as e:
        log_result("Alpha Vantage Connectivity", False, str(e))
        sys.exit(1)

    # 5. BCB
    try:
        bcb_url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados/ultimos/1?formato=json"
        res = requests.get(bcb_url, timeout=10)
        res.raise_for_status()
        log_result("BCB Connectivity", True)
    except Exception as e:
        log_result("BCB Connectivity", False, str(e))
        sys.exit(1)

    log.info("Validation complete. Ready to execute.")

if __name__ == "__main__":
    validate_env_and_connectivity()
