import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FILES_DIR = "/usr/share/nginx/files"

@app.get("/getFiles")
def list_files():
    try:
        files = os.listdir(FILES_DIR)
        file_list = [
            {
                "name": file,
                "url": f"/{file}",
                "size": os.path.getsize(os.path.join(FILES_DIR, file)),
            }
            for file in files
            if os.path.isfile(os.path.join(FILES_DIR, file))
        ]
        return JSONResponse(file_list)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

app.mount("/download", StaticFiles(directory=FILES_DIR), name="download")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)