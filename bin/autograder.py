#!/usr/bin/env python3
"""
Autograder for Program Analysis Homework 3
Compatible with Gradescope and standalone usage.
"""

import os
import sys
import json
import subprocess
import difflib
from pathlib import Path
from typing import Dict, List, Tuple, Optional


class AutoGrader:
    """Autograder for dataflow analysis homework."""

    def __init__(self, base_dir: Optional[str] = None):
        """Initialize autograder with base directory."""
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).parent.parent
        self.unit_tests_dir = self.base_dir / "tests" / "inputs"
        self.reference_dir = self.base_dir / "tests" / "reference"

        # Analysis types and their point values
        self.analysis_config = {
            "sign": {
                "name": "Sign Analysis",
                "points": 10,
                "flag": "sign",
                "dir": "sign_analysis",
            },
            "interprocedural": {
                "name": "Interprocedural Sign Analysis",
                "points": 70,
                "flag": "interprocedural-sign",
                "dir": "interprocedural",
            },
        }

        # Results storage for Gradescope
        self.results = {
            "tests": [],
            "score": 0,
            "execution_time": 0,
            "output": "",
            "visibility": "visible",
        }

    def find_test_files(self, analysis_type: str) -> List[Path]:
        """Find all test files for a given analysis type."""
        test_files = []

        # Only check unit tests directory
        dir_name = self.analysis_config[analysis_type]["dir"]
        unit_tests_path = self.unit_tests_dir / dir_name / "unit_tests"
        if unit_tests_path.exists():
            test_files.extend(sorted(unit_tests_path.glob("*.w3a")))

        return test_files

    def get_reference_output(
        self, analysis_type: str, test_file: Path
    ) -> Optional[str]:
        """Get reference output for a test file."""
        test_name = test_file.stem
        dir_name = self.analysis_config[analysis_type]["dir"]

        # Try unit tests reference directory first
        ref_file = self.reference_dir / dir_name / "unit_tests" / f"{test_name}.out"
        if ref_file.exists():
            return ref_file.read_text().strip()

        # Try main reference directory
        ref_file = self.reference_dir / dir_name / f"{test_name}.out"
        if ref_file.exists():
            return ref_file.read_text().strip()

        return None

    def run_analysis(self, analysis_type: str, test_file: Path) -> Tuple[str, str, int]:
        """Run analysis on a test file and return stdout, stderr, return_code."""
        cmd = [
            sys.executable,
            "-m",
            "bin.analyze",
            f"--{self.analysis_config[analysis_type]['flag']}",
            str(test_file),
        ]

        try:
            result = subprocess.run(
                cmd,
                cwd=self.base_dir,
                capture_output=True,
                text=True,
                timeout=30,  # 30 second timeout
            )
            return result.stdout.strip(), result.stderr.strip(), result.returncode
        except subprocess.TimeoutExpired:
            return "", "Analysis timed out after 30 seconds", 1
        except Exception as e:
            return "", f"Failed to run analysis: {str(e)}", 1

    def compare_outputs(
        self, student_output: str, reference_output: str
    ) -> Tuple[bool, str]:
        """Compare student output with reference output."""
        # Filter out lines starting with # (algorithm steps counter)
        student_lines = [
            line
            for line in student_output.strip().split("\n")
            if not line.startswith("#")
        ]
        reference_lines = [
            line
            for line in reference_output.strip().split("\n")
            if not line.startswith("#")
        ]

        if student_lines == reference_lines:
            return True, "Output matches exactly"

        # Generate diff for debugging
        diff = list(
            difflib.unified_diff(
                reference_lines,
                student_lines,
                fromfile="expected",
                tofile="student",
                lineterm="",
            )
        )

        diff_text = "\n".join(diff)
        return False, f"Output differs from expected:\n{diff_text}"

    def grade_analysis_type(self, analysis_type: str) -> Dict:
        """Grade all tests for a specific analysis type."""
        config = self.analysis_config[analysis_type]
        test_files = self.find_test_files(analysis_type)

        if not test_files:
            return {
                "name": f"{config['name']} - No Test Files",
                "score": 0,
                "max_score": config["points"],
                "output": f"No test files found for {config['name']}",
                "visibility": "visible",
            }

        total_tests = len(test_files)
        passed_tests = 0
        test_results = []

        for test_file in test_files:
            test_name = test_file.stem
            reference_output = self.get_reference_output(analysis_type, test_file)

            if reference_output is None:
                test_results.append(f"❌ {test_name}: No reference output found")
                continue

            student_output, stderr, return_code = self.run_analysis(
                analysis_type, test_file
            )

            if return_code != 0:
                test_results.append(
                    f"❌ {test_name}: Analysis failed with error: {stderr}"
                )
                continue

            matches, diff_info = self.compare_outputs(student_output, reference_output)

            if matches:
                test_results.append(f"✅ {test_name}: Passed")
                passed_tests += 1
            else:
                test_results.append(f"❌ {test_name}: Failed\n{diff_info}")

        # Calculate score based on percentage of tests passed
        score = (
            int((passed_tests / total_tests) * config["points"])
            if total_tests > 0
            else 0
        )

        return {
            "name": f"{config['name']} ({passed_tests}/{total_tests} tests passed)",
            "score": score,
            "max_score": config["points"],
            "output": "\n".join(test_results),
            "visibility": "visible",
        }

    def run_all_tests(self) -> Dict:
        """Run all tests and return results."""
        total_score = 0
        max_score = sum(config["points"] for config in self.analysis_config.values())

        # Grade each analysis type
        for analysis_type in self.analysis_config.keys():
            result = self.grade_analysis_type(analysis_type)
            self.results["tests"].append(result)
            total_score += result["score"]

        self.results["score"] = total_score
        self.results["output"] = f"Total Score: {total_score}/{max_score}"

        return self.results

    def print_results(self):
        """Print results in human-readable format."""
        print("=" * 60)
        print("PROGRAM ANALYSIS HOMEWORK 3 - AUTOGRADER RESULTS")
        print("=" * 60)

        total_score = 0
        max_score = sum(config["points"] for config in self.analysis_config.values())

        for test_result in self.results["tests"]:
            print(f"\n{test_result['name']}")
            print("-" * 40)
            print(f"Score: {test_result['score']}/{test_result['max_score']}")
            print("\nDetails:")
            print(test_result["output"])
            total_score += test_result["score"]

        print("\n" + "=" * 60)
        print(
            f"FINAL SCORE: {total_score}/{max_score} ({total_score/max_score*100:.1f}%)"
        )
        print("=" * 60)

    def save_gradescope_results(
        self, output_file: str = "/autograder/results/results.json"
    ):
        """Save results in Gradescope format."""
        # Ensure output directory exists
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w") as f:
            json.dump(self.results, f, indent=2)

        print(f"Results saved to {output_file}")


def main():
    """Main function for running autograder."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Autograder for Program Analysis Homework 3"
    )
    parser.add_argument(
        "--gradescope",
        action="store_true",
        help="Run in Gradescope mode (saves JSON results)",
    )
    parser.add_argument(
        "--output",
        default="/autograder/results/results.json",
        help="Output file for Gradescope results",
    )
    parser.add_argument("--base-dir", help="Base directory for the assignment")

    args = parser.parse_args()

    # Initialize autograder
    autograder = AutoGrader(args.base_dir)

    # Run all tests
    results = autograder.run_all_tests()

    if args.gradescope:
        # Gradescope mode: save JSON results
        autograder.save_gradescope_results(args.output)
    else:
        # Standalone mode: print human-readable results
        autograder.print_results()

    # Exit with appropriate code
    total_score = results["score"]
    max_score = sum(config["points"] for config in autograder.analysis_config.values())

    # Exit code 0 if perfect score, 1 otherwise
    sys.exit(0 if total_score == max_score else 1)


if __name__ == "__main__":
    main()
