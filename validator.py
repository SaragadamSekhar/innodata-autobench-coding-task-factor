from pathlib import Path
import subprocess
import re


def _docker(args: list[str], timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], text=True, capture_output=True, timeout=timeout)


def validate_with_docker(task: Path, image_name: str, regression_command: str = "pytest -q") -> dict:
    """Run RED, GREEN, and REGRESSION in isolated containers with no network."""
    build = _docker(["build", "-t", image_name, str(task / "environment")], timeout=1200)
    if build.returncode:
        return {"build": "FAIL", "details": build.stderr[-3000:]}

    common = ["run", "--rm", "--network", "none", "--cpus", "2", "--memory", "4g",
              "-v", f"{(task / 'tests').resolve()}:/tests:ro"]
    red = _docker(common + [image_name, "bash", "/tests/test.sh"])
    red_marker = re.search(r"AUTOBENCH_RESULT tests=(\d+) failures=(\d+) errors=(\d+)", red.stdout)
    red_status = "PASS" if (
        red.returncode != 0 and red_marker and int(red_marker.group(1)) > 0
        and int(red_marker.group(2)) > 0 and int(red_marker.group(3)) == 0
    ) else "FAIL"

    green_cmd = "bash /solution/solve.sh && bash /tests/test.sh"
    green = _docker(common + ["-v", f"{(task / 'solution').resolve()}:/solution:ro", image_name,
                              "bash", "-lc", green_cmd])
    green_marker = re.search(r"AUTOBENCH_RESULT tests=(\d+) failures=(\d+) errors=(\d+)", green.stdout)
    green_status = "PASS" if (
        green.returncode == 0 and green_marker and int(green_marker.group(1)) > 0
        and int(green_marker.group(2)) == 0 and int(green_marker.group(3)) == 0
    ) else "FAIL"

    regression = _docker(["run", "--rm", "--network", "none", "--cpus", "2", "--memory", "4g",
                          image_name, "bash", "-lc", regression_command], timeout=900)
    regression_status = "PASS" if regression.returncode == 0 else "FAIL"
    return {
        "build": "PASS", "red": red_status, "green": green_status,
        "regression": regression_status,
        "details": {"red": red.stdout[-1500:] + red.stderr[-1500:],
                    "green": green.stdout[-1500:] + green.stderr[-1500:],
                    "regression": regression.stdout[-1500:] + regression.stderr[-1500:]},
    }
