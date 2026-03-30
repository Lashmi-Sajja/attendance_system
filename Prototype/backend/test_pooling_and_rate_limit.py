"""
Test Connection Pooling and Rate Limiting

This script tests:
1. Connection pool handles concurrent requests
2. Rate limiting blocks excessive requests
"""

import asyncio
import aiohttp
import time
from datetime import datetime

API_BASE_URL = "http://localhost:8000"

async def test_connection_pooling():
    """Test that connection pool handles concurrent requests"""
    print("\n" + "="*70)
    print("TEST 1: Connection Pooling (Concurrent Requests)")
    print("="*70)
    
    async def make_request(session, i):
        try:
            start = time.time()
            async with session.get(f"{API_BASE_URL}/api/sessions/active") as response:
                elapsed = time.time() - start
                return {
                    "request": i,
                    "status": response.status,
                    "time": f"{elapsed*1000:.0f}ms"
                }
        except Exception as e:
            return {"request": i, "error": str(e)}
    
    # Make 50 concurrent requests
    async with aiohttp.ClientSession() as session:
        print(f"\n📊 Making 50 concurrent requests...")
        start_time = time.time()
        
        tasks = [make_request(session, i) for i in range(50)]
        results = await asyncio.gather(*tasks)
        
        total_time = time.time() - start_time
        
        # Analyze results
        successful = sum(1 for r in results if r.get("status") == 200)
        failed = len(results) - successful
        avg_time = sum(float(r.get("time", "0ms").replace("ms", "")) for r in results if "time" in r) / len(results)
        
        print(f"\n✅ Results:")
        print(f"  Total requests: 50")
        print(f"  Successful: {successful}")
        print(f"  Failed: {failed}")
        print(f"  Total time: {total_time:.2f}s")
        print(f"  Avg response time: {avg_time:.0f}ms")
        print(f"  Requests/sec: {50/total_time:.1f}")
        
        if successful >= 45:  # Allow some failures
            print(f"\n✓ Connection pooling working! Handled {successful}/50 concurrent requests")
        else:
            print(f"\n✗ Connection pooling may have issues. Only {successful}/50 succeeded")


async def test_rate_limiting():
    """Test that rate limiting blocks excessive requests"""
    print("\n" + "="*70)
    print("TEST 2: Rate Limiting (10 requests/min limit)")
    print("="*70)
    
    # Test endpoint that has rate limiting
    test_payload = {
        "face_embedding": [0.0] * 128  # Dummy embedding
    }
    
    async with aiohttp.ClientSession() as session:
        print(f"\n📊 Making 15 rapid requests (limit is 10/min)...")
        
        results = []
        for i in range(15):
            try:
                async with session.post(
                    f"{API_BASE_URL}/api/auth/login-with-face",
                    json=test_payload
                ) as response:
                    status = response.status
                    results.append({
                        "request": i + 1,
                        "status": status,
                        "blocked": status == 429
                    })
                    print(f"  Request {i+1}: {status} {'(BLOCKED)' if status == 429 else ''}")
            except Exception as e:
                results.append({"request": i + 1, "error": str(e)})
                print(f"  Request {i+1}: ERROR - {e}")
            
            await asyncio.sleep(0.1)  # Small delay between requests
        
        # Analyze results
        blocked = sum(1 for r in results if r.get("blocked"))
        allowed = sum(1 for r in results if r.get("status") and r.get("status") != 429)
        
        print(f"\n✅ Results:")
        print(f"  Total requests: 15")
        print(f"  Allowed: {allowed}")
        print(f"  Blocked (429): {blocked}")
        
        if blocked >= 5:  # Should block at least 5 requests
            print(f"\n✓ Rate limiting working! Blocked {blocked} excessive requests")
        else:
            print(f"\n⚠️  Rate limiting may not be working. Only blocked {blocked} requests")


async def test_rate_limit_recovery():
    """Test that rate limit resets after 1 minute"""
    print("\n" + "="*70)
    print("TEST 3: Rate Limit Recovery (Wait 60s)")
    print("="*70)
    
    test_payload = {"face_embedding": [0.0] * 128}
    
    async with aiohttp.ClientSession() as session:
        # First burst - should hit limit
        print(f"\n📊 First burst (should hit limit)...")
        for i in range(12):
            async with session.post(
                f"{API_BASE_URL}/api/auth/login-with-face",
                json=test_payload
            ) as response:
                print(f"  Request {i+1}: {response.status}")
        
        # Wait for rate limit to reset
        print(f"\n⏳ Waiting 60 seconds for rate limit to reset...")
        for remaining in range(60, 0, -10):
            print(f"  {remaining}s remaining...")
            await asyncio.sleep(10)
        
        # Second burst - should work again
        print(f"\n📊 Second burst (should work now)...")
        success_count = 0
        for i in range(5):
            async with session.post(
                f"{API_BASE_URL}/api/auth/login-with-face",
                json=test_payload
            ) as response:
                status = response.status
                print(f"  Request {i+1}: {status}")
                if status != 429:
                    success_count += 1
        
        print(f"\n✅ Results:")
        print(f"  Successful after reset: {success_count}/5")
        
        if success_count >= 4:
            print(f"\n✓ Rate limit recovery working!")
        else:
            print(f"\n⚠️  Rate limit may not be resetting properly")


async def main():
    print("\n╔════════════════════════════════════════════════════════════════╗")
    print("║     CONNECTION POOLING & RATE LIMITING TEST SUITE             ║")
    print("╚════════════════════════════════════════════════════════════════╝")
    
    print("\n⚠️  Make sure backend is running:")
    print("   cd Prototype/backend")
    print("   source venv/bin/activate")
    print("   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000")
    
    input("\nPress Enter to start tests...")
    
    try:
        # Test 1: Connection pooling
        await test_connection_pooling()
        
        # Test 2: Rate limiting
        await test_rate_limiting()
        
        # Test 3: Rate limit recovery (optional - takes 60s)
        print("\n" + "="*70)
        response = input("\nRun rate limit recovery test? (takes 60s) [y/N]: ")
        if response.lower() == 'y':
            await test_rate_limit_recovery()
        
        print("\n" + "="*70)
        print("✅ ALL TESTS COMPLETE")
        print("="*70)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
