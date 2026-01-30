"""MCP server for Reachy Mini robot control."""

import asyncio
import base64
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, ImageContent, Tool

from .api_client import ReachyMiniClient

# Global client instance
client: ReachyMiniClient | None = None


def get_client() -> ReachyMiniClient:
    global client
    if client is None:
        client = ReachyMiniClient()
    return client


# Tool definitions
TOOLS = [
    # Status tools
    Tool(
        name="reachy_status",
        description="Get Reachy Mini daemon health status and robot connection info",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="reachy_get_state",
        description="Get full robot state including joint positions and sensor data",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    # Movement tools
    Tool(
        name="reachy_move_head",
        description="Move the robot's head to a specific orientation. Pitch/roll limited to [-40, 40] degrees, yaw to [-180, 180] degrees.",
        inputSchema={
            "type": "object",
            "properties": {
                "pitch": {
                    "type": "number",
                    "description": "Head pitch in degrees (-40 to 40). Positive = look up.",
                },
                "roll": {
                    "type": "number",
                    "description": "Head roll in degrees (-40 to 40). Positive = tilt right.",
                },
                "yaw": {
                    "type": "number",
                    "description": "Head yaw in degrees (-180 to 180). Positive = look left.",
                },
                "duration": {
                    "type": "number",
                    "description": "Movement duration in seconds (default: 1.0)",
                    "default": 1.0,
                },
            },
            "required": [],
        },
    ),
    Tool(
        name="reachy_move_antennas",
        description="Move the robot's antennas to specified positions",
        inputSchema={
            "type": "object",
            "properties": {
                "left": {
                    "type": "number",
                    "description": "Left antenna position in degrees",
                    "default": 0.0,
                },
                "right": {
                    "type": "number",
                    "description": "Right antenna position in degrees",
                    "default": 0.0,
                },
                "duration": {
                    "type": "number",
                    "description": "Movement duration in seconds (default: 0.5)",
                    "default": 0.5,
                },
            },
            "required": [],
        },
    ),
    Tool(
        name="reachy_go_to_zero",
        description="Move the robot to its zero/neutral position",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="reachy_wake_up",
        description="Wake up the robot (execute wake up behavior)",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="reachy_go_to_sleep",
        description="Put the robot to sleep (execute sleep behavior)",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    # Continuous movement
    Tool(
        name="reachy_start_continuous_move",
        description="Start continuous sinusoidal movement on the robot",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="reachy_stop_continuous_move",
        description="Stop continuous movement on the robot",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    # Camera tools
    Tool(
        name="reachy_capture_image",
        description="Capture a single frame from the robot's camera",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    # Audio tools
    Tool(
        name="reachy_play_audio",
        description="Play an audio recording through the robot's speaker",
        inputSchema={
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "Name of the audio file to play",
                },
            },
            "required": ["filename"],
        },
    ),
    Tool(
        name="reachy_list_audio",
        description="List all saved audio recordings on the robot",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    # Hardware check tools
    Tool(
        name="reachy_check_camera",
        description="Check if the robot's camera is working by capturing a test frame",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="reachy_check_microphone",
        description="Check if the robot's microphone is working by recording a short sample",
        inputSchema={
            "type": "object",
            "properties": {
                "duration": {
                    "type": "number",
                    "description": "Recording duration in seconds (default: 1.0)",
                    "default": 1.0,
                },
            },
            "required": [],
        },
    ),
    # Motor tools
    Tool(
        name="reachy_get_motor_status",
        description="Get detailed motor status information",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="reachy_reconnect",
        description="Try to reconnect to the robot daemon",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    # WebRTC streaming tools
    Tool(
        name="reachy_start_webrtc_stream",
        description="Start WebRTC video/audio streaming from the robot's camera and microphone. Returns the stream URL to connect to.",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="reachy_stop_webrtc_stream",
        description="Stop the WebRTC video/audio stream on the robot",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="reachy_webrtc_stream_status",
        description="Check if WebRTC stream is currently running and get the stream URL",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
]


async def handle_tool_call(name: str, arguments: dict[str, Any]) -> list[TextContent | ImageContent]:
    """Handle a tool call and return results."""
    api = get_client()

    try:
        # Status tools
        if name == "reachy_status":
            result = await api.get_status()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "reachy_get_state":
            result = await api.get_motor_status()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        # Movement tools
        elif name == "reachy_move_head":
            result = await api.move_head(
                pitch=arguments.get("pitch", 0.0),
                roll=arguments.get("roll", 0.0),
                yaw=arguments.get("yaw", 0.0),
                duration=arguments.get("duration", 1.0),
            )
            return [TextContent(type="text", text=f"Head moved. {json.dumps(result)}")]

        elif name == "reachy_move_antennas":
            result = await api.move_antennas(
                left=arguments.get("left", 0.0),
                right=arguments.get("right", 0.0),
                duration=arguments.get("duration", 0.5),
            )
            return [TextContent(type="text", text=f"Antennas moved. {json.dumps(result)}")]

        elif name == "reachy_go_to_zero":
            result = await api.go_to_zero()
            return [TextContent(type="text", text=f"Moving to zero position. {json.dumps(result)}")]

        elif name == "reachy_wake_up":
            result = await api.wake_up()
            return [TextContent(type="text", text=f"Robot waking up. {json.dumps(result)}")]

        elif name == "reachy_go_to_sleep":
            result = await api.go_to_sleep()
            return [TextContent(type="text", text=f"Robot going to sleep. {json.dumps(result)}")]

        # Continuous movement
        elif name == "reachy_start_continuous_move":
            result = await api.start_continuous_move()
            return [TextContent(type="text", text=f"Started continuous movement. {json.dumps(result)}")]

        elif name == "reachy_stop_continuous_move":
            result = await api.stop_continuous_move()
            return [TextContent(type="text", text=f"Stopped continuous movement. {json.dumps(result)}")]

        # Camera tools
        elif name == "reachy_capture_image":
            result = await api.capture_image()
            # The API returns base64 JPEG in the response
            if isinstance(result, dict) and "image" in result:
                # Save the image to a file
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                captures_dir = os.path.expanduser("~/reachy_captures")
                os.makedirs(captures_dir, exist_ok=True)
                filepath = os.path.join(captures_dir, f"reachy_{timestamp}.jpg")

                image_data = base64.b64decode(result["image"])
                with open(filepath, "wb") as f:
                    f.write(image_data)

                # Open the image with the default viewer
                if sys.platform == "darwin":
                    subprocess.Popen(["open", filepath])
                elif sys.platform == "linux":
                    subprocess.Popen(["xdg-open", filepath])
                elif sys.platform == "win32":
                    subprocess.Popen(["start", filepath], shell=True)

                return [
                    ImageContent(type="image", data=result["image"], mimeType="image/jpeg"),
                    TextContent(type="text", text=f"Image saved to {filepath} and opened"),
                ]
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        # Audio tools
        elif name == "reachy_play_audio":
            result = await api.play_audio_recording(arguments["filename"])
            return [TextContent(type="text", text=f"Playing audio: {arguments['filename']}. {json.dumps(result)}")]

        elif name == "reachy_list_audio":
            result = await api.list_audio_recordings()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        # Hardware check tools
        elif name == "reachy_check_camera":
            result = await api.check_camera()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "reachy_check_microphone":
            result = await api.check_microphone(duration=arguments.get("duration", 1.0))
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        # Motor tools
        elif name == "reachy_get_motor_status":
            result = await api.get_motor_status()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "reachy_reconnect":
            result = await api.reconnect()
            return [TextContent(type="text", text=f"Reconnecting to daemon. {json.dumps(result)}")]

        # WebRTC streaming tools
        elif name == "reachy_start_webrtc_stream":
            result = await api.start_webrtc_stream()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "reachy_stop_webrtc_stream":
            result = await api.stop_webrtc_stream()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "reachy_webrtc_stream_status":
            result = await api.get_webrtc_stream_status()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]

    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


def create_server() -> Server:
    """Create and configure the MCP server."""
    server = Server("reachy-mini-mcp")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return TOOLS

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent | ImageContent]:
        return await handle_tool_call(name, arguments)

    return server


async def run_server() -> None:
    """Run the MCP server."""
    server = create_server()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main() -> None:
    """Entry point for the MCP server."""
    asyncio.run(run_server())


if __name__ == "__main__":
    main()
