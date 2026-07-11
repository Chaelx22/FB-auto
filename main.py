"""
Runs the full pipeline for every "pending" topic in config/topics.json:

  topic -> script (Claude) -> voiceover (ElevenLabs) -> captions (SRT)
        -> assembled video (FFmpeg) -> thumbnail (Pillow) -> Facebook Page upload

Uploads default to unpublished (published=False) so you can review before
it goes live. Change that in src/upload_facebook.py once you trust the pipeline.

Usage:
    python main.py            # process all pending topics
    python main.py --limit 1  # process just one (good for testing)
"""
import argparse
import json
import os

from dotenv import load_dotenv

load_dotenv()

from src.script_gen import generate_script
from src.tts import generate_voiceover
from src.captions import build_srt
from src.assemble import assemble_video
from src.thumbnail import make_thumbnail
from src.upload_facebook import upload_video

TOPICS_FILE = "config/topics.json"
BACKGROUND_VIDEO = "assets/backgrounds/loop_01.mp4"
BACKGROUND_STILL = "assets/backgrounds/loop_01_still.jpg"


def load_topics():
    with open(TOPICS_FILE) as f:
        return json.load(f)


def save_topics(topics):
    with open(TOPICS_FILE, "w") as f:
        json.dump(topics, f, indent=2)


def process_topic(entry: dict) -> None:
    topic_id = entry["id"]
    out_dir = f"output/{topic_id}"
    os.makedirs(out_dir, exist_ok=True)

    print(f"[{topic_id}] generating script...")
    script_data = generate_script(entry["topic"])
    with open(f"{out_dir}/script.json", "w") as f:
        json.dump(script_data, f, indent=2)

    print(f"[{topic_id}] generating voiceover...")
    generate_voiceover(
        script_data["voiceover_script"],
        f"{out_dir}/voiceover.mp3",
        f"{out_dir}/timing.json",
    )

    print(f"[{topic_id}] building captions...")
    build_srt(f"{out_dir}/timing.json", f"{out_dir}/captions.srt")

    print(f"[{topic_id}] assembling video...")
    assemble_video(
        background_path=BACKGROUND_VIDEO,
        audio_path=f"{out_dir}/voiceover.mp3",
        srt_path=f"{out_dir}/captions.srt",
        out_path=f"{out_dir}/final_video.mp4",
    )

    print(f"[{topic_id}] generating thumbnail...")
    make_thumbnail(
        title=script_data["title"],
        background_path=BACKGROUND_STILL,
        out_path=f"{out_dir}/thumbnail.jpg",
    )

    print(f"[{topic_id}] uploading to Facebook Page (unpublished)...")
    video_id = upload_video(
        video_path=f"{out_dir}/final_video.mp4",
        title=script_data["title"],
        description=script_data["description"],
        thumbnail_path=f"{out_dir}/thumbnail.jpg",
        published=False,
    )
    print(f"[{topic_id}] done -> https://facebook.com/{video_id}")

    entry["status"] = "done"
    entry["video_id"] = video_id


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    topics = load_topics()
    pending = [t for t in topics if t["status"] == "pending"]
    if args.limit:
        pending = pending[: args.limit]

    if not pending:
        print("No pending topics in config/topics.json")
        return

    for entry in pending:
        try:
            process_topic(entry)
        except Exception as e:
            print(f"[{entry['id']}] FAILED: {e}")
            entry["status"] = "failed"
        save_topics(topics)


if __name__ == "__main__":
    main()
