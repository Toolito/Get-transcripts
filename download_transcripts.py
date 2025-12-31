#!/usr/bin/env python3
"""
YouTube Transcript Downloader
Downloads transcripts from YouTube channels, playlists, or individual videos
and formats them for optimal AI ingestion.
"""

import os
import sys
import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import urlparse, parse_qs

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class YouTubeTranscriptDownloader:
    """Main class for downloading YouTube transcripts."""

    def __init__(self, api_key: Optional[str] = None, output_dir: str = "transcripts"):
        """
        Initialize the downloader.

        Args:
            api_key: YouTube Data API v3 key (required for channel/playlist enumeration)
            output_dir: Directory to save transcript files
        """
        self.api_key = api_key or os.getenv("YOUTUBE_API_KEY")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.youtube = None

        if self.api_key:
            self.youtube = build("youtube", "v3", developerKey=self.api_key)

    def extract_video_id(self, url: str) -> Optional[str]:
        """
        Extract video ID from various YouTube URL formats.

        Args:
            url: YouTube URL or video ID

        Returns:
            Video ID or None if not found
        """
        # If it's already a video ID (11 characters, alphanumeric and -_)
        if re.match(r'^[a-zA-Z0-9_-]{11}$', url):
            return url

        # Parse URL
        parsed = urlparse(url)

        # Standard watch URL
        if parsed.hostname in ['www.youtube.com', 'youtube.com', 'm.youtube.com']:
            if parsed.path == '/watch':
                return parse_qs(parsed.query).get('v', [None])[0]
            # Shortened URL
            elif parsed.path.startswith('/v/'):
                return parsed.path.split('/')[2]

        # Shortened youtu.be URL
        elif parsed.hostname == 'youtu.be':
            return parsed.path[1:]

        return None

    def extract_playlist_id(self, url: str) -> Optional[str]:
        """
        Extract playlist ID from YouTube URL.

        Args:
            url: YouTube playlist URL or ID

        Returns:
            Playlist ID or None if not found
        """
        # If it's already a playlist ID
        if re.match(r'^[a-zA-Z0-9_-]+$', url) and not re.match(r'^[a-zA-Z0-9_-]{11}$', url):
            return url

        parsed = urlparse(url)
        if parsed.hostname in ['www.youtube.com', 'youtube.com']:
            if 'list' in parse_qs(parsed.query):
                return parse_qs(parsed.query)['list'][0]

        return None

    def extract_channel_id(self, url_or_id: str) -> Optional[str]:
        """
        Extract channel ID from URL or handle various channel identifier formats.

        Args:
            url_or_id: YouTube channel URL, handle, or ID

        Returns:
            Channel ID or None if not found
        """
        # If it's already a channel ID (starts with UC)
        if url_or_id.startswith('UC') and len(url_or_id) == 24:
            return url_or_id

        parsed = urlparse(url_or_id)
        if parsed.hostname in ['www.youtube.com', 'youtube.com']:
            # /channel/UC...
            if parsed.path.startswith('/channel/'):
                return parsed.path.split('/')[2]
            # /@username or /c/channelname - need API to resolve
            elif parsed.path.startswith('/@') or parsed.path.startswith('/c/'):
                username = parsed.path.split('/')[1].lstrip('@')
                return self.get_channel_id_from_username(username)
            # /user/username
            elif parsed.path.startswith('/user/'):
                username = parsed.path.split('/')[2]
                return self.get_channel_id_from_username(username)

        # Assume it's a username/handle
        return self.get_channel_id_from_username(url_or_id.lstrip('@'))

    def get_channel_id_from_username(self, username: str) -> Optional[str]:
        """
        Get channel ID from username using YouTube API.

        Args:
            username: Channel username or handle

        Returns:
            Channel ID or None
        """
        if not self.youtube:
            print("Error: YouTube API key required for channel username resolution")
            return None

        try:
            # Try by username
            request = self.youtube.channels().list(
                part="id",
                forUsername=username
            )
            response = request.execute()

            if response.get('items'):
                return response['items'][0]['id']

            # Try by handle (new format)
            request = self.youtube.search().list(
                part="snippet",
                q=username,
                type="channel",
                maxResults=1
            )
            response = request.execute()

            if response.get('items'):
                return response['items'][0]['snippet']['channelId']

        except HttpError as e:
            print(f"Error resolving channel username: {e}")

        return None

    def get_playlist_videos(self, playlist_id: str) -> List[Dict]:
        """
        Get all video IDs from a playlist.

        Args:
            playlist_id: YouTube playlist ID

        Returns:
            List of video metadata dictionaries
        """
        if not self.youtube:
            print("Error: YouTube API key required for playlist enumeration")
            return []

        videos = []
        next_page_token = None

        try:
            while True:
                request = self.youtube.playlistItems().list(
                    part="snippet,contentDetails",
                    playlistId=playlist_id,
                    maxResults=50,
                    pageToken=next_page_token
                )
                response = request.execute()

                for item in response.get('items', []):
                    snippet = item['snippet']
                    videos.append({
                        'video_id': item['contentDetails']['videoId'],
                        'title': snippet['title'],
                        'channel': snippet['channelTitle'],
                        'published_at': snippet['publishedAt'],
                    })

                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break

        except HttpError as e:
            print(f"Error fetching playlist videos: {e}")

        return videos

    def get_channel_videos(self, channel_id: str) -> List[Dict]:
        """
        Get all video IDs from a channel.

        Args:
            channel_id: YouTube channel ID

        Returns:
            List of video metadata dictionaries
        """
        if not self.youtube:
            print("Error: YouTube API key required for channel enumeration")
            return []

        # First, get the "uploads" playlist for the channel
        try:
            request = self.youtube.channels().list(
                part="contentDetails",
                id=channel_id
            )
            response = request.execute()

            if not response.get('items'):
                print(f"Channel not found: {channel_id}")
                return []

            uploads_playlist_id = response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
            return self.get_playlist_videos(uploads_playlist_id)

        except HttpError as e:
            print(f"Error fetching channel videos: {e}")
            return []

    def get_video_details(self, video_id: str) -> Optional[Dict]:
        """
        Get detailed information about a video.

        Args:
            video_id: YouTube video ID

        Returns:
            Video metadata dictionary or None
        """
        if not self.youtube:
            # Return minimal info if no API key
            return {
                'video_id': video_id,
                'title': f'Video {video_id}',
                'channel': 'Unknown',
                'published_at': '',
                'duration': '',
                'description': '',
            }

        try:
            request = self.youtube.videos().list(
                part="snippet,contentDetails",
                id=video_id
            )
            response = request.execute()

            if not response.get('items'):
                return None

            item = response['items'][0]
            snippet = item['snippet']

            return {
                'video_id': video_id,
                'title': snippet['title'],
                'channel': snippet['channelTitle'],
                'published_at': snippet['publishedAt'],
                'duration': item['contentDetails']['duration'],
                'description': snippet.get('description', ''),
            }

        except HttpError as e:
            print(f"Error fetching video details for {video_id}: {e}")
            return None

    def download_transcript(
        self,
        video_id: str,
        include_timestamps: bool = False,
        languages: List[str] = ['en']
    ) -> Optional[str]:
        """
        Download transcript for a single video.

        Args:
            video_id: YouTube video ID
            include_timestamps: Whether to include timestamps in output
            languages: Preferred languages (in order of preference)

        Returns:
            Transcript text or None if unavailable
        """
        try:
            # Try to get transcript in preferred languages
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

            # Try to find a transcript in preferred languages
            transcript = None
            for lang in languages:
                try:
                    transcript = transcript_list.find_transcript([lang])
                    break
                except:
                    continue

            # If no preferred language found, get any available transcript
            if not transcript:
                transcript = transcript_list.find_generated_transcript(['en'])

            # Fetch the transcript
            transcript_data = transcript.fetch()

            # Format transcript
            if include_timestamps:
                lines = []
                for entry in transcript_data:
                    timestamp = self.format_timestamp(entry['start'])
                    text = entry['text']
                    lines.append(f"[{timestamp}] {text}")
                return '\n'.join(lines)
            else:
                # Clean format for AI ingestion (no timestamps)
                return ' '.join([entry['text'] for entry in transcript_data])

        except TranscriptsDisabled:
            print(f"  ⚠ Transcripts disabled for video {video_id}")
        except NoTranscriptFound:
            print(f"  ⚠ No transcript found for video {video_id}")
        except VideoUnavailable:
            print(f"  ⚠ Video {video_id} is unavailable")
        except Exception as e:
            print(f"  ⚠ Error downloading transcript for {video_id}: {e}")

        return None

    def format_timestamp(self, seconds: float) -> str:
        """
        Format seconds into HH:MM:SS or MM:SS format.

        Args:
            seconds: Time in seconds

        Returns:
            Formatted timestamp string
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"

    def sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename to be filesystem-safe.

        Args:
            filename: Original filename

        Returns:
            Sanitized filename
        """
        # Remove or replace invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)
        # Replace multiple spaces with single space
        filename = re.sub(r'\s+', ' ', filename)
        # Trim and limit length
        filename = filename.strip()[:200]
        return filename

    def create_markdown(
        self,
        video_metadata: Dict,
        transcript: str,
        include_timestamps: bool = False
    ) -> str:
        """
        Create markdown formatted content for AI ingestion.

        Args:
            video_metadata: Video metadata dictionary
            transcript: Transcript text
            include_timestamps: Whether timestamps are included

        Returns:
            Formatted markdown string
        """
        lines = []

        # Title
        lines.append(f"# {video_metadata['title']}")
        lines.append("")

        # Metadata
        lines.append("## Video Metadata")
        lines.append("")
        lines.append(f"- **Channel**: {video_metadata['channel']}")
        lines.append(f"- **Video ID**: {video_metadata['video_id']}")
        lines.append(f"- **Video URL**: https://www.youtube.com/watch?v={video_metadata['video_id']}")

        if video_metadata.get('published_at'):
            pub_date = video_metadata['published_at'].split('T')[0]
            lines.append(f"- **Published**: {pub_date}")

        if video_metadata.get('duration'):
            lines.append(f"- **Duration**: {video_metadata['duration']}")

        lines.append("")

        # Description (if available and not empty)
        if video_metadata.get('description') and video_metadata['description'].strip():
            lines.append("## Description")
            lines.append("")
            lines.append(video_metadata['description'])
            lines.append("")

        # Transcript
        lines.append("## Transcript")
        lines.append("")
        if include_timestamps:
            lines.append("*(Timestamps included)*")
            lines.append("")
        lines.append(transcript)

        return '\n'.join(lines)

    def process_video(
        self,
        video_id: str,
        output_path: Path,
        include_timestamps: bool = False,
        languages: List[str] = ['en']
    ) -> bool:
        """
        Process a single video: download transcript and save to file.

        Args:
            video_id: YouTube video ID
            output_path: Path to save the markdown file
            include_timestamps: Whether to include timestamps
            languages: Preferred languages

        Returns:
            True if successful, False otherwise
        """
        # Get video details
        video_metadata = self.get_video_details(video_id)
        if not video_metadata:
            print(f"  ✗ Could not fetch metadata for {video_id}")
            return False

        print(f"  Processing: {video_metadata['title']}")

        # Download transcript
        transcript = self.download_transcript(
            video_id,
            include_timestamps=include_timestamps,
            languages=languages
        )

        if not transcript:
            return False

        # Create markdown content
        markdown_content = self.create_markdown(
            video_metadata,
            transcript,
            include_timestamps
        )

        # Save to file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown_content, encoding='utf-8')
        print(f"  ✓ Saved to {output_path}")

        return True

    def process_videos(
        self,
        videos: List[Dict],
        folder_name: str,
        include_timestamps: bool = False,
        languages: List[str] = ['en'],
        create_combined: bool = False
    ) -> None:
        """
        Process multiple videos.

        Args:
            videos: List of video metadata dictionaries
            folder_name: Subfolder name for organizing transcripts
            include_timestamps: Whether to include timestamps
            languages: Preferred languages
            create_combined: Whether to create a combined file
        """
        output_folder = self.output_dir / self.sanitize_filename(folder_name)
        output_folder.mkdir(parents=True, exist_ok=True)

        successful = 0
        failed = 0
        combined_content = []

        print(f"\nProcessing {len(videos)} videos...")

        for i, video in enumerate(videos, 1):
            video_id = video['video_id']
            title = self.sanitize_filename(video['title'])
            output_path = output_folder / f"{i:03d}_{video_id}_{title}.md"

            print(f"\n[{i}/{len(videos)}]")

            if self.process_video(video_id, output_path, include_timestamps, languages):
                successful += 1
                if create_combined:
                    combined_content.append(output_path.read_text(encoding='utf-8'))
            else:
                failed += 1

        # Create combined file if requested
        if create_combined and combined_content:
            combined_path = self.output_dir / f"{self.sanitize_filename(folder_name)}_combined.md"
            combined_text = "\n\n---\n\n".join(combined_content)
            combined_path.write_text(combined_text, encoding='utf-8')
            print(f"\n✓ Combined file saved to {combined_path}")

        print(f"\n{'='*60}")
        print(f"Summary: {successful} successful, {failed} failed")
        print(f"Output directory: {output_folder}")
        print(f"{'='*60}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Download YouTube transcripts optimized for AI ingestion"
    )

    # Input sources (mutually exclusive)
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument(
        '--channel',
        help='YouTube channel URL, ID, or @handle'
    )
    source_group.add_argument(
        '--playlist',
        help='YouTube playlist URL or ID'
    )
    source_group.add_argument(
        '--videos',
        help='Comma-separated list of video IDs or URLs'
    )

    # Options
    parser.add_argument(
        '--output-dir',
        default='transcripts',
        help='Output directory for transcripts (default: transcripts)'
    )
    parser.add_argument(
        '--include-timestamps',
        action='store_true',
        help='Include timestamps in transcripts (default: no timestamps for cleaner AI ingestion)'
    )
    parser.add_argument(
        '--languages',
        default='en',
        help='Comma-separated list of preferred language codes (default: en)'
    )
    parser.add_argument(
        '--combined',
        action='store_true',
        help='Also create a combined file with all transcripts'
    )
    parser.add_argument(
        '--api-key',
        help='YouTube Data API v3 key (or set YOUTUBE_API_KEY env var)'
    )

    args = parser.parse_args()

    # Initialize downloader
    downloader = YouTubeTranscriptDownloader(
        api_key=args.api_key,
        output_dir=args.output_dir
    )

    languages = [lang.strip() for lang in args.languages.split(',')]

    try:
        if args.channel:
            print(f"Fetching videos from channel: {args.channel}")
            channel_id = downloader.extract_channel_id(args.channel)
            if not channel_id:
                print("Error: Could not extract channel ID")
                sys.exit(1)

            videos = downloader.get_channel_videos(channel_id)
            if not videos:
                print("No videos found or error occurred")
                sys.exit(1)

            # Use channel name from first video
            folder_name = videos[0]['channel'] if videos else channel_id
            downloader.process_videos(
                videos,
                folder_name,
                args.include_timestamps,
                languages,
                args.combined
            )

        elif args.playlist:
            print(f"Fetching videos from playlist: {args.playlist}")
            playlist_id = downloader.extract_playlist_id(args.playlist)
            if not playlist_id:
                print("Error: Could not extract playlist ID")
                sys.exit(1)

            videos = downloader.get_playlist_videos(playlist_id)
            if not videos:
                print("No videos found or error occurred")
                sys.exit(1)

            downloader.process_videos(
                videos,
                f"playlist_{playlist_id}",
                args.include_timestamps,
                languages,
                args.combined
            )

        elif args.videos:
            video_inputs = [v.strip() for v in args.videos.split(',')]
            videos = []

            print(f"Processing {len(video_inputs)} video(s)...")
            for video_input in video_inputs:
                video_id = downloader.extract_video_id(video_input)
                if video_id:
                    video_metadata = downloader.get_video_details(video_id)
                    if video_metadata:
                        videos.append(video_metadata)
                    else:
                        print(f"Warning: Could not fetch metadata for {video_input}")
                else:
                    print(f"Warning: Could not extract video ID from {video_input}")

            if not videos:
                print("No valid videos found")
                sys.exit(1)

            downloader.process_videos(
                videos,
                "videos",
                args.include_timestamps,
                languages,
                args.combined
            )

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
