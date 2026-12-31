import uvicorn
import sys
import os

if __name__ == "__main__":
    # Ensure current directory is in sys.path
    app_dir = os.path.dirname(os.path.abspath(__file__))
    if app_dir not in sys.path:
        sys.path.insert(0, app_dir)

    print("=" * 60)
    print(" SAMMAYNAY PHARMA - BPAIR ABSORBENT COTTON PORTAL")
    print(" Server launching on: http://127.0.0.1:8000")
    print(" Admin Dashboard:    http://127.0.0.1:8000/admin")
    print(" Swagger API Docs:   http://127.0.0.1:8000/docs")
    print("=" * 60)

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
