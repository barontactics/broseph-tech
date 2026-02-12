#!/usr/bin/env python3
"""
Content Generation Script using Anthropic Claude API

This script takes analyzed transcript data and generates engaging TFT content
following the content generation system prompt guidelines.
"""

import json
import os
from pathlib import Path
from anthropic import Anthropic
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class ContentGenerator:
    """Generates TFT content using Claude API based on transcript analysis."""

    def __init__(self, api_key: str = None):
        """Initialize with Anthropic API key."""
        self.api_key = api_key or os.environ.get('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")

        self.client = Anthropic(api_key=self.api_key)
        self.system_prompt = self._load_system_prompt()

    def _load_system_prompt(self) -> str:
        """Load the content generation system prompt."""
        prompt_path = Path(__file__).parent / "content_generation_system_prompt.md"
        with open(prompt_path, 'r') as f:
            return f.read()

    def _load_analysis(self, analysis_path: str) -> dict:
        """Load the transcript analysis JSON."""
        with open(analysis_path, 'r') as f:
            return json.load(f)

    def _load_transcript(self, transcript_path: str) -> str:
        """Load the original transcript."""
        with open(transcript_path, 'r') as f:
            return f.read()

    def _build_prompt(self, transcript: str, analysis: dict) -> str:
        """Build the prompt for Claude including transcript and analysis."""
        prompt = f"""I need you to create engaging TFT educational content based on this coaching session.

# TRANSCRIPT ANALYSIS SUMMARY

Total segments analyzed: {analysis['total_segments_analyzed']}
Most discussed category: {analysis['summary']['most_discussed_category']}
Deepest coverage: {analysis['summary']['deepest_category']}

## Category Breakdown:
"""

        # Add category summaries
        for category, info in sorted(analysis['categories'].items(),
                                      key=lambda x: x[1]['total_depth'],
                                      reverse=True):
            prompt += f"\n### {category.replace('_', ' ').title()}\n"
            prompt += f"- Segments: {info['segment_count']}\n"
            prompt += f"- Average Depth: {info['avg_depth']:.1f}\n"
            prompt += f"- Top concepts covered:\n"
            for concept in info['top_concepts'][:3]:
                prompt += f"  * {concept['excerpt'][:150]}...\n"

        prompt += f"\n\n# FULL TRANSCRIPT\n\n{transcript}\n\n"

        prompt += """
# YOUR TASK

**CRITICAL: You must ONLY use information that appears in the transcript above. Do NOT invent, hallucinate, or add details not present in the actual conversation.**

Based on the transcript and analysis above, create a comprehensive content script that follows these guidelines:

1. **Create an engaging opening** that hooks viewers and communicates the core value proposition
2. **Identify the main problem/leak** that players face based on what's discussed in the transcript
3. **Structure content by game stages** (Early/Mid/Late game) - ONLY if discussed in transcript
4. **Include specific examples** directly quoted or paraphrased from the transcript
5. **Create a clear hierarchy** of what's important at each stage
6. **Highlight "Broseph Tech" moments** - unique strategic insights actually mentioned in the transcript
7. **End with actionable takeaways** viewers can immediately use

## Important Guidelines:
- **ONLY reference units, items, comps, and strategies explicitly mentioned in the transcript**
- **Quote or closely paraphrase actual dialogue from the transcript**
- **If a section (like Positioning or Augments) wasn't discussed much, keep it brief or note "limited discussion in session"**
- **Do NOT fill gaps with general TFT knowledge - stick to what was actually coached**

## Output Format:

Please structure your response as:

### OPENING HOOK
[Engaging intro that hooks viewers - reference actual topics from THIS session]

### CORE PROBLEM
[What common mistake/leak was addressed in THIS coaching session?]

### EARLY GAME (Stages 1-3)
[Stage-by-stage breakdown - ONLY what was discussed in transcript]

### MID GAME (Stage 4)
[Critical decisions covered in the coaching session]

### LATE GAME (Stage 5+)
[Win conditions discussed in THIS session]

### ITEMIZATION GUIDE
[Items and itemization decisions from THIS transcript]

### AUGMENT SELECTION
[Augments discussed in THIS session - omit if not covered]

### POSITIONING
[Positioning principles from THIS coaching session - omit if not covered]

### BOARD VARIATIONS
[Variations discussed in THIS specific session]

### CLOSING & TAKEAWAYS
[3-5 key actionable points directly from THIS coaching session]

Make it engaging, educational, and immediately actionable. Focus on the "why" behind decisions as explained in the transcript, not just "what" to do. **Stay faithful to the source material.**
"""

        return prompt

    def generate_content(self, transcript_path: str, analysis_path: str,
                        output_path: str = None) -> str:
        """
        Generate content from transcript and analysis.

        Args:
            transcript_path: Path to the transcript file
            analysis_path: Path to the analysis JSON file
            output_path: Optional path to save the generated content

        Returns:
            Generated content as string
        """
        print("Loading transcript and analysis...")
        transcript = self._load_transcript(transcript_path)
        analysis = self._load_analysis(analysis_path)

        print("Building prompt...")
        prompt = self._build_prompt(transcript, analysis)

        print("Generating content with Claude...")
        print("(This may take a minute for long transcripts...)")

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=16000,
            temperature=1,
            system=self.system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        content = response.content[0].text

        if output_path:
            with open(output_path, 'w') as f:
                f.write(content)
            print(f"Content saved to: {output_path}")

        return content


def main():
    """Main execution function."""
    import sys

    if len(sys.argv) < 3:
        print("Usage: python generate_content.py <transcript_file> <analysis_file> [output_file]")
        print("\nExample:")
        print("  python generate_content.py broseph-transcripts/marcel_p_transcript.txt \\")
        print("         broseph-transcripts/marcel_p_transcript.analysis.json \\")
        print("         broseph-scripts/marcel_p_script.md")
        sys.exit(1)

    transcript_file = sys.argv[1]
    analysis_file = sys.argv[2]
    output_file = sys.argv[3] if len(sys.argv) > 3 else None

    # Auto-generate output filename if not provided
    if not output_file:
        transcript_path = Path(transcript_file)
        output_file = transcript_path.parent.parent / "broseph-scripts" / f"{transcript_path.stem}_script.md"
        output_file.parent.mkdir(exist_ok=True)

    try:
        generator = ContentGenerator()
        content = generator.generate_content(transcript_file, analysis_file, output_file)

        print("\n" + "="*60)
        print("CONTENT GENERATION COMPLETE!")
        print("="*60)
        print(f"\nGenerated {len(content)} characters of content")

        # Print preview
        print("\n--- PREVIEW (first 500 characters) ---")
        print(content[:500] + "...")

    except ValueError as e:
        print(f"Error: {e}")
        print("\nPlease set your ANTHROPIC_API_KEY environment variable:")
        print("  export ANTHROPIC_API_KEY='your-api-key-here'")
        sys.exit(1)
    except Exception as e:
        print(f"Error generating content: {e}")
        raise


if __name__ == "__main__":
    main()
