#!/usr/bin/env python3
"""
Transcript Analysis System for TFT Coaching Videos

This script analyzes coaching video transcripts and categorizes core concepts
into well-structured, in-depth content categories.

The system works in phases:
1. Extract all discussed topics from the transcript
2. Identify core gameplay concepts (meta-concepts)
3. Categorize concepts by type (strategic, tactical, mechanical, etc.)
4. Score each concept by depth and importance
5. Generate structured output with proper categorization
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict


class TranscriptAnalyzer:
    """Analyzes TFT coaching transcripts and extracts core concepts."""

    # Core concept categories for TFT gameplay
    CONCEPT_CATEGORIES = {
        "opening_strategy": {
            "description": "Early game decisions, component priority, opening lines",
            "keywords": ["opener", "component", "carousel", "stage 2", "early game", "defensive", "AP component"]
        },
        "board_transitions": {
            "description": "Mid-game transitions, board flexibility, pivot points",
            "keywords": ["transition", "pivot", "flex", "board", "mid game", "level 7", "level 8"]
        },
        "positioning": {
            "description": "Unit placement, hex positioning, matchup-specific adjustments",
            "keywords": ["position", "hex", "main tank", "backline", "front", "corner", "side"]
        },
        "itemization": {
            "description": "Item priority, item flexibility, component slams",
            "keywords": ["item", "slam", "BIS", "tank item", "offensive", "adaptive", "QSS", "titans"]
        },
        "economy": {
            "description": "Gold management, leveling tempo, when to roll",
            "keywords": ["econ", "gold", "level", "roll", "interest", "tempo", "fast 9"]
        },
        "team_composition": {
            "description": "Specific comps, trait synergies, unit priorities",
            "keywords": ["comp", "trait", "synergy", "bruiser", "invoker", "seraphine", "brawl"]
        },
        "scouting": {
            "description": "Lobby awareness, contested angles, adaptation",
            "keywords": ["scout", "contest", "lobby", "angle", "flexible", "open"]
        },
        "augment_selection": {
            "description": "Augment evaluation, augment synergies with comps",
            "keywords": ["augment", "prismatic", "gold", "silver", "combat augment", "econ augment"]
        }
    }

    def __init__(self, transcript_path: str):
        self.transcript_path = Path(transcript_path)
        self.transcript = self._load_transcript()
        self.concepts = defaultdict(list)

    def _load_transcript(self) -> str:
        """Load the transcript from file."""
        with open(self.transcript_path, 'r') as f:
            return f.read()

    def _split_into_segments(self) -> List[str]:
        """Split transcript into meaningful conversation segments."""
        # Split by speaker changes or topic shifts (indicated by pauses)
        segments = re.split(r'[.!?]\s+(?=[A-Z])', self.transcript)
        # Filter out very short segments (likely noise)
        return [s.strip() for s in segments if len(s.strip()) > 50]

    def _calculate_depth_score(self, segment: str) -> int:
        """
        Calculate how in-depth a segment is based on:
        - Length and detail
        - Use of specific terminology
        - Presence of examples or explanations
        """
        score = 0

        # Length factor (longer = more detailed)
        score += min(len(segment) // 200, 5)

        # Specific examples or scenarios
        if any(indicator in segment.lower() for indicator in ['example', 'like', 'for instance', 'such as']):
            score += 2

        # Numerical specificity (levels, gold amounts, etc.)
        if re.search(r'\b\d+\b', segment):
            score += 1

        # Conditional logic (shows strategic depth)
        if any(word in segment.lower() for word in ['if', 'unless', 'depending', 'either', 'or']):
            score += 2

        # Comparative analysis
        if any(word in segment.lower() for word in ['better', 'worse', 'stronger', 'weaker', 'prefer']):
            score += 1

        return score

    def analyze(self) -> Dict:
        """
        Main analysis method.
        Returns a structured dict of categorized concepts with depth scores.
        """
        segments = self._split_into_segments()

        for segment in segments:
            depth_score = self._calculate_depth_score(segment)

            # Only include segments with meaningful depth
            if depth_score < 2:
                continue

            # Categorize the segment
            matched_categories = self._categorize_segment(segment)

            for category in matched_categories:
                self.concepts[category].append({
                    "content": segment,
                    "depth_score": depth_score,
                    "keywords_matched": self._get_matched_keywords(segment, category)
                })

        # Sort each category by depth score (most in-depth first)
        for category in self.concepts:
            self.concepts[category].sort(key=lambda x: x['depth_score'], reverse=True)

        return self._generate_analysis_report()

    def _categorize_segment(self, segment: str) -> List[str]:
        """Determine which categories a segment belongs to."""
        segment_lower = segment.lower()
        matched = []

        for category, info in self.CONCEPT_CATEGORIES.items():
            # Count keyword matches
            matches = sum(1 for keyword in info['keywords'] if keyword in segment_lower)
            # If segment matches multiple keywords, it's likely about this category
            if matches >= 2:
                matched.append(category)

        return matched if matched else ["general_gameplay"]

    def _get_matched_keywords(self, segment: str, category: str) -> List[str]:
        """Get the specific keywords that matched for this category."""
        segment_lower = segment.lower()
        return [kw for kw in self.CONCEPT_CATEGORIES.get(category, {}).get('keywords', [])
                if kw in segment_lower]

    def _generate_analysis_report(self) -> Dict:
        """Generate a comprehensive analysis report."""
        report = {
            "transcript_file": str(self.transcript_path),
            "total_segments_analyzed": sum(len(v) for v in self.concepts.values()),
            "categories": {}
        }

        for category, segments in sorted(self.concepts.items(), key=lambda x: len(x[1]), reverse=True):
            if not segments:
                continue

            category_info = self.CONCEPT_CATEGORIES.get(category, {})

            report["categories"][category] = {
                "description": category_info.get("description", "General gameplay discussion"),
                "segment_count": len(segments),
                "total_depth": sum(s['depth_score'] for s in segments),
                "avg_depth": sum(s['depth_score'] for s in segments) / len(segments),
                "top_concepts": [
                    {
                        "excerpt": s['content'][:200] + "..." if len(s['content']) > 200 else s['content'],
                        "depth_score": s['depth_score'],
                        "keywords": s['keywords_matched']
                    }
                    for s in segments[:5]  # Top 5 most in-depth
                ]
            }

        # Add summary statistics
        report["summary"] = {
            "most_discussed_category": max(self.concepts.items(), key=lambda x: len(x[1]))[0] if self.concepts else None,
            "deepest_category": max(
                ((cat, sum(s['depth_score'] for s in segs)) for cat, segs in self.concepts.items()),
                key=lambda x: x[1]
            )[0] if self.concepts else None
        }

        return report


def main():
    """Main execution function."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python analyze_transcript.py <transcript_file>")
        sys.exit(1)

    transcript_file = sys.argv[1]

    print(f"Analyzing transcript: {transcript_file}")
    analyzer = TranscriptAnalyzer(transcript_file)
    report = analyzer.analyze()

    # Save report as JSON
    output_file = Path(transcript_file).with_suffix('.analysis.json')
    with open(output_file, 'w') as f:
        json.dump(report, f, indent=2)

    print(f"\nAnalysis complete! Report saved to: {output_file}")
    print(f"\nTotal segments analyzed: {report['total_segments_analyzed']}")
    print(f"Categories identified: {len(report['categories'])}")
    print(f"\nMost discussed: {report['summary']['most_discussed_category']}")
    print(f"Deepest coverage: {report['summary']['deepest_category']}")

    print("\n=== Category Breakdown ===")
    for category, info in sorted(report['categories'].items(),
                                  key=lambda x: x[1]['total_depth'],
                                  reverse=True):
        print(f"\n{category.replace('_', ' ').title()}:")
        print(f"  Segments: {info['segment_count']}")
        print(f"  Avg Depth: {info['avg_depth']:.1f}")
        print(f"  Total Depth: {info['total_depth']}")


if __name__ == "__main__":
    main()
