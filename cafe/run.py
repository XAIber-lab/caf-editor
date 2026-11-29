"""Start CAFE:  python run.py  (then open http://127.0.0.1:5000).

Without OPENAI_API_KEY (or with MOCK=1) everything is simulated locally.
"""
import os

from cafstudio import config, create_app

app = create_app()

if __name__ == "__main__":
    print(f"CAFE on http://127.0.0.1:{os.environ.get('PORT', '5000')}  "
          f"({'MOCK mode, no API calls' if config.MOCK else 'live: ' + config.IMAGE_MODEL})")
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")),
            debug=os.environ.get("DEBUG") == "1", threaded=True)
