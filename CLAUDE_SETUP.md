# Claude Code Setup for Reachy Mini MCP

## Configuration

Add this to `~/.claude/claude_code_config.json`:

```json
{
  "mcpServers": {
    "reachy-mini": {
      "command": "uv",
      "args": ["run", "--directory", "/Users/johnb/reachy-mini-mcp", "reachy-mini-mcp"],
      "env": {
        "REACHY_HOST": "localhost",
        "REACHY_SSH_USER": "reachy"
      }
    }
  }
}
```

If your Reachy Mini is on a different machine, change `REACHY_HOST` to its IP address.

## Testing

1. Start your Reachy Mini daemon (`reachy-mini-daemon`)
2. Restart Claude Code to load the MCP server
3. Try commands like:
   - "Wave hello with Reachy"
   - "Make Reachy look up and to the left"
   - "Show me what Reachy sees"
   - "Make Reachy happy"
   - "What is Reachy's current state?"

## Available Tools

| Tool | Description |
|------|-------------|
| `reachy_status` | Get daemon health status |
| `reachy_get_state` | Get full robot state (joints, sensors) |
| `reachy_move_head` | Move head (pitch, roll, yaw in degrees) |
| `reachy_look_at` | Look at world coordinates (x, y, z in mm) |
| `reachy_move_body` | Rotate body yaw (-160° to +160°) |
| `reachy_play_animation` | Play animation (wave, nod, dance, goto_sleep, wake_up) |
| `reachy_antenna_happy` | Happy antenna expression |
| `reachy_antenna_sad` | Sad antenna expression |
| `reachy_antenna_wiggle` | Wiggle antennas |
| `reachy_enable_motors` | Enable motors (stiff mode) |
| `reachy_disable_motors` | Disable motors (limp mode) |
| `reachy_gravity_compensation` | Enable soft mode (moveable by hand) |
| `reachy_capture_image` | Capture camera frame |
| `reachy_say` | Text-to-speech |
| `reachy_play_sound` | Play sound file |
| `reachy_start_webrtc_stream` | Start WebRTC video/audio streaming |
| `reachy_stop_webrtc_stream` | Stop WebRTC streaming |
| `reachy_webrtc_stream_status` | Check if stream is running |

## Movement Limits

| Joint | Range |
|-------|-------|
| Head Pitch/Roll | -40° to +40° |
| Head Yaw | -180° to +180° |
| Body Yaw | -160° to +160° |
