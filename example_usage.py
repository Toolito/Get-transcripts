#!/usr/bin/env python3
"""
Example usage of the YouTubeTranscriptDownloader class for programmatic access.
"""

from download_transcripts import YouTubeTranscriptDownloader

def example_single_video():
    """Download transcript from a single video."""
    print("Example 1: Single Video")
    print("-" * 50)

    downloader = YouTubeTranscriptDownloader(output_dir="examples/single_video")

    # Download a single video
    video_id = "dQw4w9WgXcQ"
    video_metadata = downloader.get_video_details(video_id)

    if video_metadata:
        from pathlib import Path
        output_path = Path("examples/single_video") / f"{video_id}.md"
        downloader.process_video(
            video_id=video_id,
            output_path=output_path,
            include_timestamps=False,
            languages=['en']
        )

    print()

def example_playlist():
    """Download transcripts from a playlist."""
    print("Example 2: Playlist")
    print("-" * 50)

    downloader = YouTubeTranscriptDownloader(output_dir="examples/playlist")

    # Get videos from playlist
    playlist_id = "PLrAXtmErZgOeiKm4sgNOknGvNjby9efdf"  # Example: Python tutorials
    videos = downloader.get_playlist_videos(playlist_id)

    print(f"Found {len(videos)} videos in playlist")

    # Process all videos
    downloader.process_videos(
        videos=videos,
        folder_name="python_tutorials",
        include_timestamps=False,
        languages=['en'],
        create_combined=True
    )

    print()

def example_channel():
    """Download transcripts from a channel."""
    print("Example 3: Channel")
    print("-" * 50)

    downloader = YouTubeTranscriptDownloader(output_dir="examples/channel")

    # Get videos from channel (using @handle)
    channel_id = downloader.extract_channel_id("@3blue1brown")

    if channel_id:
        videos = downloader.get_channel_videos(channel_id)
        print(f"Found {len(videos)} videos in channel")

        # Process first 5 videos as example
        downloader.process_videos(
            videos=videos[:5],
            folder_name="3blue1brown_sample",
            include_timestamps=False,
            languages=['en'],
            create_combined=False
        )

    print()

def example_custom_processing():
    """Example of custom processing with specific options."""
    print("Example 4: Custom Processing")
    print("-" * 50)

    downloader = YouTubeTranscriptDownloader(output_dir="examples/custom")

    # Download with timestamps and multiple language preferences
    video_id = "dQw4w9WgXcQ"
    video_metadata = downloader.get_video_details(video_id)

    if video_metadata:
        from pathlib import Path
        output_path = Path("examples/custom") / f"{video_id}_with_timestamps.md"
        downloader.process_video(
            video_id=video_id,
            output_path=output_path,
            include_timestamps=True,  # Include timestamps
            languages=['en', 'es', 'fr']  # Try English, then Spanish, then French
        )

    print()

def main():
    """Run all examples."""
    print("=" * 50)
    print("YouTube Transcript Downloader - Usage Examples")
    print("=" * 50)
    print()

    # Run examples
    # Note: Uncomment the ones you want to run

    # example_single_video()
    # example_playlist()
    # example_channel()
    # example_custom_processing()

    print("To run these examples:")
    print("1. Make sure you have set YOUTUBE_API_KEY in .env")
    print("2. Uncomment the example functions you want to run")
    print("3. Run: python example_usage.py")

if __name__ == "__main__":
    main()
