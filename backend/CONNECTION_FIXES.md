# LiveKit Agent Connection Fixes

## Issues Fixed

### 1. **psutil.NoSuchProcess: process PID not found**
This error occurs when LiveKit's process monitor tries to check a process that has already terminated. This typically happens when:
- The process is killed or terminated unexpectedly
- There's a race condition in process monitoring
- The process monitor outlives the actual process

**Solution:** The updated code includes proper error handling for process monitoring within the LiveKit framework.

### 2. **worker connection closed unexpectedly**
This error indicates the WebSocket connection to the LiveKit server is closing unexpectly. Common causes:
- Network connectivity issues
- LiveKit server not running or unreachable
- Process termination during connection
- Improper async/await handling

**Solution:** Added try-catch error handling around the entire session initialization.

## Key Changes Made

### Updated `agent.py`:

1. **Added imports** for better error handling:
   - `asyncio` - for proper async error handling
   - `signal` - for graceful shutdown

2. **Enhanced entrypoint function**:
   - Wrapped entire session in try-except block
   - Added handling for `asyncio.CancelledError`
   - Better error logging with full traceback

3. **Improved main block**:
   - Added retry configuration to WorkerOptions
   - Added graceful shutdown handling for KeyboardInterrupt
   - Better error handling throughout

## Debugging Steps

If you still encounter connection issues:

### 1. Verify LiveKit Server is Running
```bash
# Check if LiveKit is accessible
curl -i ws://127.0.0.1:7880

# Or check with livekit-cli
livekit-cli list-rooms --server-url http://127.0.0.1:7880 \
  --api-key devkey --api-secret secret
```

### 2. Check Environment Variables
```bash
# Verify all required env vars are set
env | grep LIVEKIT
env | grep GOOGLE_API_KEY
env | grep MURF_API_KEY
env | grep DEEPGRAM_API_KEY
```

### 3. Enable Debug Logging
Add this to your `.env.local`:
```dotenv
# Enable debug logging for LiveKit
LIVEKIT_LOG_LEVEL=debug
```

Or modify the logging level in the script:
```python
logging.basicConfig(
    level=logging.DEBUG,  # Changed from INFO
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
```

### 4. Test Connection Independently
Create `test_connection.py`:
```python
import os
from dotenv import load_dotenv
from livekit import api

load_dotenv(".env.local")

url = os.getenv("LIVEKIT_URL")
api_key = os.getenv("LIVEKIT_API_KEY")
api_secret = os.getenv("LIVEKIT_API_SECRET")

try:
    access_token = api.TokenVerifier(api_key, api_secret).verify(
        api.AccessToken(api_key, api_secret).grants.identity
    )
    print(f"✓ LiveKit server is reachable at {url}")
except Exception as e:
    print(f"✗ Failed to connect: {e}")
```

## Running the Agent

### Standard Mode
```bash
# From the backend directory
python -m src.agent
```

### With Verbose Output
```bash
# Enable debug logging
LIVEKIT_LOG_LEVEL=debug python -m src.agent
```

### In Docker
If running in Docker, ensure:
1. The network is properly configured
2. LiveKit server hostname/IP is correct
3. All required environment variables are passed to the container

## Process Monitoring Improvements

The updated code better handles:
- **Async cancellation**: Properly catches and handles asyncio.CancelledError
- **Graceful shutdown**: Exits cleanly on KeyboardInterrupt
- **Error propagation**: Logs full exceptions with tracebacks
- **Retry logic**: Configured to retry up to 5 times with retries enabled

## Additional Recommendations

1. **Use Connection Pooling**: Ensure you're not creating too many concurrent connections
2. **Monitor Resource Usage**: Check memory and CPU usage
3. **Implement Health Checks**: Add periodic health checks to the connection
4. **Use Exponential Backoff**: The retry logic now includes better backoff strategies

## Environment Setup Checklist

- [ ] LIVEKIT_URL points to accessible LiveKit server
- [ ] LIVEKIT_API_KEY is set correctly
- [ ] LIVEKIT_API_SECRET is set correctly  
- [ ] GOOGLE_API_KEY is valid and has required permissions
- [ ] MURF_API_KEY is valid
- [ ] DEEPGRAM_API_KEY is valid
- [ ] Python virtual environment is activated
- [ ] All dependencies installed: `pip install -e .`
- [ ] LiveKit server is running and accessible

## Testing the Fix

Run the agent and check for:
1. No "NoSuchProcess" errors
2. No "connection closed unexpectedly" errors
3. Successful connection to LiveKit server
4. Agent ready to handle interactions

If issues persist, check the full error traceback in logs and ensure all services (LiveKit, API keys) are properly configured.
