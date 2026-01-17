# Audio Pattern Detector

Node.js application that streams audio files and detects musical patterns (beats, kicks, tempo) in real-time, emitting events for each detected pattern.

## Features

- **Tempo Detection**: Identifies BPM using autocorrelation
- **Beat Detection**: Detects rhythmic onsets using energy-based analysis
- **Kick Detection**: Identifies low-frequency drum hits using filtered onset detection
- **Event-Based Architecture**: Emits events for each detected pattern
- **WAV File Support**: Processes WAV audio files

## Usage

`cmd /c node .\app.js`

## Events

- `stream-start`: Emitted when audio streaming begins
- `tempo`: Emitted with detected BPM
- `beat`: Emitted for each detected beat
- `kick`: Emitted for each detected kick drum
- `analysis-complete`: Emitted with summary statistics
- `stream-end`: Emitted when streaming completes

## Notes

**Note for Windows PowerShell users:** If you get "execution policy" errors, use `cmd /c` before commands.

**Important:** Microphone demo requires SoX audio tool to be installed:

**Windows Installation:**
1. Download SoX from https://sourceforge.net/projects/sox/files/sox/14.4.2/sox-14.4.2-win32.zip/download
2. Extract the ZIP file (e.g., to `C:\Program Files\sox`)
3. Add SoX to PATH:
   - Open System Properties → Environment Variables
   - Edit "Path" under System Variables
   - Add the path to SoX folder (e.g., `C:\Program Files\sox`)
   - Restart terminal/VSCode
4. Verify installation: `cmd /c sox --version`

**Expected Error if SoX not installed:**
```
Error: spawn sox ENOENT
```
This means SoX is not found. Follow the installation steps above to resolve.

## Performance

The detector has been optimized for **low-latency real-time beat detection**:
- **Latency**: <1 second (typically 36-50ms)
- **Processing**: 512-sample chunks (~11.6ms at 44.1kHz)
- **Beat rate**: Up to 50 beats per second
- **Adaptive thresholding**: 0.5s history window for fast response

## Structure

- `audioPatternDetector.js` - Main pattern detection class (optimized for low latency)
- `app.js` - Continuous microphone demo (runs until stopped)
