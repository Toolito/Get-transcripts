# YouTube Transcript Downloader

A powerful tool to download YouTube transcripts from channels, playlists, or individual videos, with output optimized for AI ingestion and analysis.

## Features

- **Multiple Input Sources**: Download transcripts from:
  - Entire YouTube channels (by URL, @handle, or channel ID)
  - Playlists (by URL or ID)
  - Individual videos or lists of videos

- **Maximum Accuracy**: Uses the official YouTube Transcript API to get the most accurate transcripts available
  - Prioritizes official captions over auto-generated ones
  - Supports multiple languages
  - Fallback options for best availability

- **AI-Optimized Output**: Markdown format designed for optimal AI consumption
  - Clean, structured format
  - Comprehensive metadata (title, channel, URL, publish date, duration)
  - Optional timestamps (disabled by default for cleaner AI ingestion)
  - Video descriptions included

- **Flexible Organization**:
  - Individual markdown file per video
  - Optional combined file with all transcripts
  - Organized in folders by channel/playlist

- **GitHub Actions Integration**: Automated workflow to download transcripts on demand

## Quick Start

### Prerequisites

1. **Python 3.8+** installed
2. **YouTube Data API v3 Key** (required for channel/playlist enumeration)
   - Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
   - Create a new project or select existing one
   - Enable "YouTube Data API v3"
   - Create credentials (API Key)
   - Copy your API key

### Installation

1. Clone this repository:
```bash
git clone https://github.com/yourusername/Get-transcripts.git
cd Get-transcripts
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up your API key:
```bash
cp .env.example .env
# Edit .env and add your YOUTUBE_API_KEY
```

## Usage

### Command Line Interface

#### Download from a Channel

```bash
# Using channel URL
python download_transcripts.py --channel "https://www.youtube.com/@channelname"

# Using @handle
python download_transcripts.py --channel "@channelname"

# Using channel ID
python download_transcripts.py --channel "UCxxxxxxxxxxxxxxxxxxxxxx"
```

#### Download from a Playlist

```bash
# Using playlist URL
python download_transcripts.py --playlist "https://www.youtube.com/playlist?list=PLxxxxxx"

# Using playlist ID
python download_transcripts.py --playlist "PLxxxxxx"
```

#### Download Specific Videos

```bash
# Single video
python download_transcripts.py --videos "dQw4w9WgXcQ"

# Multiple videos (comma-separated)
python download_transcripts.py --videos "dQw4w9WgXcQ,9bZkp7q19f0,jNQXAC9IVRw"

# Using full URLs
python download_transcripts.py --videos "https://www.youtube.com/watch?v=dQw4w9WgXcQ,https://youtu.be/9bZkp7q19f0"
```

### Advanced Options

```bash
# Include timestamps in transcripts
python download_transcripts.py --channel "@channelname" --include-timestamps

# Create a combined file with all transcripts
python download_transcripts.py --playlist "PLxxxxxx" --combined

# Specify preferred languages (tries in order)
python download_transcripts.py --channel "@channelname" --languages "en,es,fr"

# Custom output directory
python download_transcripts.py --videos "dQw4w9WgXcQ" --output-dir "my_transcripts"

# Pass API key directly (instead of using .env)
python download_transcripts.py --channel "@channelname" --api-key "YOUR_API_KEY"
```

### GitHub Actions

This repository includes a GitHub Actions workflow for automated transcript downloads.

#### Setup

1. Add your YouTube API key as a repository secret:
   - Go to your repository Settings → Secrets and variables → Actions
   - Click "New repository secret"
   - Name: `YOUTUBE_API_KEY`
   - Value: Your API key

2. Go to the "Actions" tab in your repository
3. Select "Download YouTube Transcripts" workflow
4. Click "Run workflow"
5. Fill in the parameters:
   - **Source type**: Choose `channel`, `playlist`, or `videos`
   - **Source value**: Enter the channel URL/@handle, playlist URL/ID, or video IDs
   - **Include timestamps**: Check to include timestamps (unchecked by default)
   - **Languages**: Comma-separated language codes (default: `en`)
   - **Create combined file**: Check to create a single combined file
   - **Commit results**: Check to commit transcripts to the repository (unchecked will only upload as artifact)

6. Click "Run workflow"

The transcripts will be:
- Saved to the `transcripts/` directory
- Committed to the repository (if enabled)
- Available as a downloadable artifact

## Output Format

Each video generates a markdown file with the following structure:

```markdown
# Video Title

## Video Metadata

- **Channel**: Channel Name
- **Video ID**: xxxxxxxxxxx
- **Video URL**: https://www.youtube.com/watch?v=xxxxxxxxxxx
- **Published**: 2024-01-15
- **Duration**: PT15M30S

## Description

[Video description text]

## Transcript

[Full transcript text, optimized for AI ingestion]
```

### Why This Format?

**Optimized for AI ingestion:**
- **No timestamps by default**: Removes noise, making it easier for AI models to understand the content flow
- **Structured metadata**: Clear section headers help AI models identify different types of information
- **Clean text**: Proper spacing and formatting for better parsing
- **Complete context**: Includes title, description, and metadata for full understanding

**Optional timestamps**: Enable with `--include-timestamps` when time-specific information is important.

### File Organization

```
transcripts/
├── Channel Name/
│   ├── 001_videoID_Video_Title.md
│   ├── 002_videoID_Another_Video.md
│   └── ...
├── playlist_PLxxxxxx/
│   ├── 001_videoID_Video_Title.md
│   └── ...
└── Channel_Name_combined.md (if --combined flag used)
```

## Configuration Options

### Command Line Arguments

| Argument | Description | Required | Default |
|----------|-------------|----------|---------|
| `--channel` | Channel URL, @handle, or ID | Yes* | - |
| `--playlist` | Playlist URL or ID | Yes* | - |
| `--videos` | Comma-separated video IDs/URLs | Yes* | - |
| `--output-dir` | Output directory | No | `transcripts` |
| `--include-timestamps` | Include timestamps | No | `false` |
| `--languages` | Preferred languages (comma-separated) | No | `en` |
| `--combined` | Create combined file | No | `false` |
| `--api-key` | YouTube API key | No | From env |

*One of `--channel`, `--playlist`, or `--videos` is required.

### Environment Variables

Create a `.env` file in the root directory:

```env
YOUTUBE_API_KEY=your_api_key_here
```

## Limitations & Notes

1. **API Quota**: YouTube Data API v3 has daily quota limits (10,000 units/day for free tier)
   - Channel videos: ~3-5 units per video
   - Playlist items: ~3-5 units per video
   - Consider this when downloading large channels

2. **Transcripts Availability**:
   - Not all videos have transcripts available
   - The tool will skip videos without transcripts and report them
   - Official captions are more accurate than auto-generated ones

3. **Rate Limiting**:
   - The tool respects YouTube's rate limits
   - For very large channels, consider processing in batches

4. **Languages**:
   - Specify preferred languages with `--languages en,es,fr`
   - Tool will try languages in order and fall back to any available transcript

## Troubleshooting

### "No transcripts found"
- The video may not have captions/transcripts enabled
- Try a different video or check if captions exist on YouTube

### "API quota exceeded"
- You've hit the daily limit for YouTube API calls
- Wait until quota resets (midnight Pacific Time)
- Consider upgrading your API quota or processing fewer videos

### "Could not extract channel ID"
- Verify the channel URL format is correct
- Try using the @handle format: `@channelname`
- Some channels may use legacy URLs; try finding the channel ID directly

### "Missing API key"
- Ensure `YOUTUBE_API_KEY` is set in `.env` file
- Or pass it with `--api-key` argument
- Verify the API key is valid and YouTube Data API v3 is enabled

## Examples

### Example 1: Download educational channel for research

```bash
python download_transcripts.py \
  --channel "@3blue1brown" \
  --languages "en" \
  --combined \
  --output-dir "research/math_videos"
```

### Example 2: Get specific tutorial videos

```bash
python download_transcripts.py \
  --videos "dQw4w9WgXcQ,9bZkp7q19f0" \
  --include-timestamps \
  --output-dir "tutorials"
```

### Example 3: Archive a playlist

```bash
python download_transcripts.py \
  --playlist "PLrAXtmErZgOeiKm4sgNOknGvNjby9efdf" \
  --combined
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License - feel free to use this tool for any purpose.

## Acknowledgments

- [youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api) - For transcript extraction
- [Google YouTube Data API v3](https://developers.google.com/youtube/v3) - For channel/playlist enumeration
