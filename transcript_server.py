"""
YouTube Transcript Backend Server
==================================
Built for youtube-transcript-api v1.2.4

SETUP:
  pip3.11 install youtube-transcript-api flask flask-cors

RUN:
  python3.11 transcript_server.py

Server runs at: http://localhost:5050
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound, VideoUnavailable
import re

app = Flask(__name__)
CORS(app)


def extract_video_id(url_or_id):
    patterns = [
        r'(?:v=|\/embed\/|\/shorts\/|youtu\.be\/)([a-zA-Z0-9_-]{11})',
        r'^([a-zA-Z0-9_-]{11})$'
    ]
    for p in patterns:
        m = re.search(p, url_or_id)
        if m:
            return m.group(1)
    return None


@app.route('/transcript', methods=['GET'])
def get_transcript():
    video_id = request.args.get('id', '').strip()
    if not video_id:
        return jsonify({'error': 'No video ID provided'}), 400

    extracted = extract_video_id(video_id)
    if not extracted:
        return jsonify({'error': 'Invalid video ID or URL'}), 400

    video_id = extracted

    try:
        # v1.2.4 API — fetch directly
        ytt_api = YouTubeTranscriptApi()

        # Try English first, then any language
        transcript_data = None
        language_used = 'en'

        try:
            transcript_data = ytt_api.fetch(video_id, languages=['en', 'en-US', 'en-GB'])
            language_used = 'en'
        except Exception:
            pass

        if not transcript_data:
            try:
                transcript_data = ytt_api.fetch(video_id)
                language_used = 'auto'
            except Exception:
                pass

        if not transcript_data:
            return jsonify({'error': 'No captions found for this video.'}), 404

        # Build segments — v1.2.4 returns FetchedTranscript object
        segments = []
        for item in transcript_data:
            # item is a FetchedTranscriptSnippet object
            try:
                start = float(item.start)
                dur = float(item.duration) if hasattr(item, 'duration') else 2.0
                text = str(item.text).strip()
            except Exception:
                # fallback for dict style
                start = float(item.get('start', 0))
                dur = float(item.get('duration', 2.0))
                text = str(item.get('text', '')).strip()

            if text:
                segments.append({
                    'start': start,
                    'dur': dur,
                    'text': text
                })

        if not segments:
            return jsonify({'error': 'Transcript was empty.'}), 404

        full_text = ' '.join(s['text'] for s in segments)

        return jsonify({
            'success': True,
            'video_id': video_id,
            'language': language_used,
            'segments': segments,
            'full_text': full_text,
            'word_count': len(full_text.split()),
            'segment_count': len(segments)
        })

    except TranscriptsDisabled:
        return jsonify({'error': 'Transcripts are disabled for this video.'}), 404
    except NoTranscriptFound:
        return jsonify({'error': 'No transcript found for this video.'}), 404
    except VideoUnavailable:
        return jsonify({'error': 'This video is unavailable or private.'}), 404
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    print("=" * 50)
    print("  YouTube Transcript Server v1.2.4")
    print("  Running at: http://localhost:5050")
    print("  Open yt-transcriber.html in your browser")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5050, debug=False)
