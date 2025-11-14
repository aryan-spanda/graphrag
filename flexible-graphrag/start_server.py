import uvicorn

if __name__ == "__main__":
    # Run without auto-reload to prevent interruptions during processing
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=False,  # Disabled to prevent processing interruptions
        log_level="info"
    )
