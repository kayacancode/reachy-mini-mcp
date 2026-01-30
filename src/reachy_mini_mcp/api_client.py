"""REST API client for Reachy Mini daemon."""

import asyncio
import os
from typing import Any

import httpx


class ReachyMiniClient:
    """Async HTTP client for Reachy Mini daemon REST API."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        timeout: float = 10.0,
    ):
        self.host = host or os.environ.get("REACHY_HOST", "localhost")
        self.port = port or int(os.environ.get("REACHY_PORT", "8042"))
        self.base_url = f"http://{self.host}:{self.port}"
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
            )
        return self._client

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        client = await self._get_client()
        response = await client.get(path, params=params)
        response.raise_for_status()
        return response.json()

    async def _post(self, path: str, json: dict[str, Any] | None = None) -> dict[str, Any]:
        client = await self._get_client()
        response = await client.post(path, json=json or {})
        response.raise_for_status()
        return response.json()

    async def _delete(self, path: str) -> dict[str, Any]:
        client = await self._get_client()
        response = await client.delete(path)
        response.raise_for_status()
        return response.json()

    # ===================
    # Status endpoints
    # ===================
    async def get_connection_status(self) -> dict[str, Any]:
        """Get current connection status."""
        return await self._get("/api/connection_status")

    async def get_system_stats(self) -> dict[str, Any]:
        """Get system resource usage (CPU, RAM, disk)."""
        return await self._get("/api/system_stats")

    async def get_daemon_status(self) -> dict[str, Any]:
        """Get daemon status including state, version, control loop stats."""
        return await self._get("/api/daemon_status")

    async def get_status(self) -> dict[str, Any]:
        """Get overall robot status."""
        return await self._get("/api/status")

    async def get_motor_status(self) -> dict[str, Any]:
        """Get detailed motor status."""
        return await self._get("/api/motor_status")

    async def get_robot_info(self) -> dict[str, Any]:
        """Get robot variant and version information."""
        return await self._get("/api/robot_info")

    async def reconnect(self) -> dict[str, Any]:
        """Try to reconnect to daemon."""
        return await self._post("/api/reconnect")

    # ===================
    # Movement endpoints
    # ===================
    async def move_head(
        self,
        pitch: float = 0.0,
        roll: float = 0.0,
        yaw: float = 0.0,
        duration: float = 1.0,
    ) -> dict[str, Any]:
        """Move head to specified orientation."""
        return await self._post("/api/move_head", json={
            "pitch": self._clamp(pitch, -40, 40),
            "roll": self._clamp(roll, -40, 40),
            "yaw": self._clamp(yaw, -180, 180),
            "duration": duration,
        })

    async def move_antennas(
        self,
        left: float = 0.0,
        right: float = 0.0,
        duration: float = 0.5,
    ) -> dict[str, Any]:
        """Move antennas to specified positions."""
        return await self._post("/api/move_antennas", json={
            "left": left,
            "right": right,
            "duration": duration,
        })

    async def go_to_zero(self) -> dict[str, Any]:
        """Move to zero/neutral position."""
        return await self._post("/api/go_to_zero")

    async def wake_up(self) -> dict[str, Any]:
        """Execute wake up behavior."""
        return await self._post("/api/wake_up")

    async def go_to_sleep(self) -> dict[str, Any]:
        """Execute sleep behavior."""
        return await self._post("/api/go_to_sleep")

    # ===================
    # Continuous movement
    # ===================
    async def start_continuous_move(self) -> dict[str, Any]:
        """Start continuous sinusoidal movement."""
        return await self._post("/api/continuous_move/start")

    async def stop_continuous_move(self) -> dict[str, Any]:
        """Stop continuous movement."""
        return await self._post("/api/continuous_move/stop")

    async def get_continuous_move_status(self) -> dict[str, Any]:
        """Get continuous movement status."""
        return await self._get("/api/continuous_move/status")

    # ===================
    # Audio endpoints
    # ===================
    async def start_audio_recording(self) -> dict[str, Any]:
        """Start recording audio."""
        return await self._post("/api/audio/start_recording")

    async def stop_audio_recording(self) -> dict[str, Any]:
        """Stop recording and save audio file."""
        return await self._post("/api/audio/stop_recording")

    async def list_audio_recordings(self) -> dict[str, Any]:
        """List all saved recordings."""
        return await self._get("/api/audio/list")

    async def download_audio_recording(self, filename: str) -> bytes:
        """Download a recording file."""
        client = await self._get_client()
        response = await client.get(f"/api/audio/download/{filename}")
        response.raise_for_status()
        return response.content

    async def play_audio_recording(self, filename: str) -> dict[str, Any]:
        """Play a recording through the robot's speaker."""
        return await self._post(f"/api/audio/play/{filename}")

    async def delete_audio_recording(self, filename: str) -> dict[str, Any]:
        """Delete a recording."""
        return await self._delete(f"/api/audio/delete/{filename}")

    # ===================
    # Camera endpoints
    # ===================
    async def capture_image(self) -> dict[str, Any]:
        """Capture and return current camera frame as base64 JPEG."""
        # Use hardware camera_check endpoint as workaround for /api/camera/capture 503 errors
        return await self._get("/api/hardware/camera_check")

    async def get_camera_stream_url(self) -> str:
        """Get URL for MJPEG camera stream."""
        return f"{self.base_url}/api/camera/stream"

    async def save_capture(self) -> dict[str, Any]:
        """Save current frame to file."""
        return await self._post("/api/camera/save")

    async def list_captures(self) -> dict[str, Any]:
        """List all saved captures."""
        return await self._get("/api/camera/list")

    async def download_capture(self, filename: str) -> bytes:
        """Download a capture file."""
        client = await self._get_client()
        response = await client.get(f"/api/camera/download/{filename}")
        response.raise_for_status()
        return response.content

    async def delete_capture(self, filename: str) -> dict[str, Any]:
        """Delete a capture."""
        return await self._delete(f"/api/camera/delete/{filename}")

    # ===================
    # Test endpoints
    # ===================
    async def run_rotation_validation(
        self,
        roll_angle: float = 90.0,
        duration: float = 2.0,
    ) -> dict[str, Any]:
        """Run the advanced rotation validation test."""
        return await self._post("/api/test/rotation_validation", json={
            "roll_angle": roll_angle,
            "duration": duration,
        })

    async def get_last_rotation_result(self) -> dict[str, Any]:
        """Get the last rotation test result."""
        return await self._get("/api/test/last_rotation_result")

    # ===================
    # Motor endpoints
    # ===================
    async def get_serial_info(self) -> dict[str, Any]:
        """Get detected serial port info."""
        return await self._get("/api/motors/serial_info")

    async def scan_motors(self, baudrate: int = 1000000) -> dict[str, Any]:
        """Scan for all motor IDs on the bus."""
        return await self._get("/api/motors/scan", params={"baudrate": baudrate})

    async def scan_baudrates(self) -> dict[str, Any]:
        """Scan all common baudrates to find motors."""
        return await self._get("/api/motors/scan_baudrates")

    async def check_all_motors(self, baudrate: int = 1000000) -> dict[str, Any]:
        """Check configuration of all motors."""
        return await self._get("/api/motors/check_all", params={"baudrate": baudrate})

    async def control_motor_led(self, motor_id: int, state: bool) -> dict[str, Any]:
        """Turn motor LED on or off."""
        return await self._post("/api/motors/led", json={
            "motor_id": motor_id,
            "state": state,
        })

    async def get_motor_presets(self) -> dict[str, Any]:
        """Get available motor preset configurations."""
        return await self._get("/api/motors/presets")

    async def get_motor_positions(
        self,
        baudrate: int = 1000000,
        validate_sleep: bool = False,
    ) -> dict[str, Any]:
        """Read current position of all motors (daemon-off mode)."""
        return await self._get("/api/motors/positions", params={
            "baudrate": baudrate,
            "validate_sleep": validate_sleep,
        })

    async def reflash_motor(
        self,
        from_id: int,
        from_baudrate: int,
        target_motor_name: str,
    ) -> dict[str, Any]:
        """Reflash a motor to a preset configuration.

        WARNING: This will reconfigure the motor's ID, baudrate, offset, angle limits, etc.
        """
        return await self._post("/api/motors/reflash", json={
            "from_id": from_id,
            "from_baudrate": from_baudrate,
            "target_motor_name": target_motor_name,
        })

    # ===================
    # Hardware check endpoints
    # ===================
    async def check_camera(self) -> dict[str, Any]:
        """Check camera by capturing a frame directly."""
        return await self._get("/api/hardware/camera_check")

    async def check_microphone(self, duration: float = 1.0) -> dict[str, Any]:
        """Check microphone by recording a short sample directly."""
        return await self._get("/api/hardware/mic_check", params={"duration": duration})

    async def list_audio_devices(self) -> dict[str, Any]:
        """List all available audio input devices."""
        return await self._get("/api/hardware/list_audio_devices")

    @staticmethod
    def _clamp(value: float, min_val: float, max_val: float) -> float:
        """Clamp value to range for safety."""
        return max(min_val, min(max_val, value))

    # ===================
    # WebRTC Streaming
    # ===================
    async def start_webrtc_stream(self) -> dict[str, Any]:
        """Start WebRTC video/audio streaming on the robot via SSH."""
        ssh_user = os.environ.get("REACHY_SSH_USER", "reachy")

        # GStreamer WebRTC pipeline command
        gst_cmd = (
            'gst-launch-1.0 webrtcsink run-signalling-server=true '
            'meta="meta,name=reachymini" name=ws '
            'libcamerasrc ! capsfilter caps=video/x-raw,width=1280,height=720,framerate=60/1,format=YUY2,colorimetry=bt709,interlace-mode=progressive ! '
            'queue ! v4l2h264enc extra-controls="controls,repeat_sequence_header=1" ! '
            "'video/x-h264,level=(string)4' ! ws. "
            'alsasrc device=hw:4 ! queue ! audioconvert ! audioresample ! opusenc ! '
            'audio/x-opus,rate=48000,channels=2 ! ws.'
        )

        # Run via SSH in background using nohup
        ssh_cmd = f"nohup {gst_cmd} > /tmp/webrtc_stream.log 2>&1 & echo $!"

        try:
            proc = await asyncio.create_subprocess_exec(
                "ssh", "-o", "StrictHostKeyChecking=no",
                f"{ssh_user}@{self.host}",
                ssh_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()

            if proc.returncode == 0:
                pid = stdout.decode().strip()
                return {
                    "status": "started",
                    "pid": pid,
                    "stream_url": f"http://{self.host}:8443",
                    "message": f"WebRTC stream started with PID {pid}. Connect to http://{self.host}:8443",
                }
            else:
                return {
                    "status": "error",
                    "error": stderr.decode().strip(),
                }
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def stop_webrtc_stream(self) -> dict[str, Any]:
        """Stop WebRTC streaming on the robot via SSH."""
        ssh_user = os.environ.get("REACHY_SSH_USER", "reachy")

        # Kill any running gst-launch processes
        ssh_cmd = "pkill -f 'gst-launch.*webrtcsink' || true"

        try:
            proc = await asyncio.create_subprocess_exec(
                "ssh", "-o", "StrictHostKeyChecking=no",
                f"{ssh_user}@{self.host}",
                ssh_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()

            return {
                "status": "stopped",
                "message": "WebRTC stream stopped",
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def get_webrtc_stream_status(self) -> dict[str, Any]:
        """Check if WebRTC stream is running on the robot."""
        ssh_user = os.environ.get("REACHY_SSH_USER", "reachy")

        ssh_cmd = "pgrep -f 'gst-launch.*webrtcsink' || echo 'not_running'"

        try:
            proc = await asyncio.create_subprocess_exec(
                "ssh", "-o", "StrictHostKeyChecking=no",
                f"{ssh_user}@{self.host}",
                ssh_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()

            output = stdout.decode().strip()
            if output == "not_running":
                return {
                    "status": "stopped",
                    "running": False,
                }
            else:
                pids = output.split("\n")
                return {
                    "status": "running",
                    "running": True,
                    "pids": pids,
                    "stream_url": f"http://{self.host}:8443",
                }
        except Exception as e:
            return {"status": "error", "error": str(e)}
