/**
 * Audio-Driven Robot Dance Controller
 *
 * Listens to microphone, detects beats, triggers robot dances via WebSocket
 */

const AudioPatternDetector = require('./audioPatternDetector');
const WebSocket = require('ws');

// Configuration
const ROBOT_WS_URL = process.env.ROBOT_WS_URL || 'ws://localhost:8765';
const DANCE_ON_BEAT = true;      // Trigger dance on beat
const DANCE_ON_KICK = false;     // Trigger dance on kick (bass)
const MIN_DANCE_INTERVAL = 7000; // Minimum ms between dance triggers (match dance duration)
const BEAT_THRESHOLD = 8;        // Number of beats before triggering dance

console.log('=== Audio-Driven Robot Dance Controller ===\n');

// WebSocket connection to robot
let ws = null;
let wsConnected = false;
let lastDanceTime = 0;
let beatCounter = 0;
let currentDanceId = 0;

function connectToRobot() {
  console.log(`Connecting to robot at ${ROBOT_WS_URL}...`);

  ws = new WebSocket(ROBOT_WS_URL);

  ws.on('open', () => {
    wsConnected = true;
    console.log('✅ Connected to robot WebSocket\n');

    // Get available programs
    ws.send(JSON.stringify({ action: 'get_programs' }));
  });

  ws.on('message', (data) => {
    try {
      const msg = JSON.parse(data);
      console.log('🤖 Robot:', msg.event, msg.data ? JSON.stringify(msg.data).substring(0, 50) : '');
    } catch (e) {
      console.log('🤖 Robot:', data.toString());
    }
  });

  ws.on('close', () => {
    wsConnected = false;
    console.log('❌ Disconnected from robot, reconnecting in 3s...');
    setTimeout(connectToRobot, 3000);
  });

  ws.on('error', (err) => {
    console.error('WebSocket error:', err.message);
  });
}

function triggerDance(danceId) {
  if (!wsConnected) {
    console.log('⚠️  Robot not connected, skipping dance');
    return false;
  }

  const now = Date.now();
  if (now - lastDanceTime < MIN_DANCE_INTERVAL) {
    console.log('⏳ Dance cooldown, skipping');
    return false;
  }

  lastDanceTime = now;

  const cmd = { action: 'dance', program_id: danceId };
  ws.send(JSON.stringify(cmd));
  console.log(`\n🕺 TRIGGERED DANCE ${danceId}!\n`);

  return true;
}

function selectNextDance() {
  // Cycle through dances or pick random
  // currentDanceId = Math.floor(Math.random() * 20);  // Random
  currentDanceId = (currentDanceId + 1) % 20;  // Sequential
  return currentDanceId;
}

// Connect to robot
connectToRobot();

// Create audio detector
const detector = new AudioPatternDetector();

let startTime = null;
let totalBeats = 0;
let totalKicks = 0;

detector.on('mic-start', () => {
  startTime = Date.now();
  console.log('🎤 Microphone started - listening for beats...\n');
});

detector.on('beat', (data) => {
  totalBeats++;
  beatCounter++;

  const timestamp = new Date(data.timestamp).toLocaleTimeString();
  console.log(`💥 BEAT #${totalBeats} (energy: ${data.energy.toFixed(4)}) [${timestamp}]`);

  // Trigger dance every N beats
  if (DANCE_ON_BEAT && beatCounter >= BEAT_THRESHOLD) {
    beatCounter = 0;
    const danceId = selectNextDance();
    triggerDance(danceId);
  }
});

detector.on('kick', (data) => {
  totalKicks++;
  console.log(`   🥁 KICK #${totalKicks} (intensity: ${data.intensity.toFixed(4)})`);

  if (DANCE_ON_KICK) {
    const danceId = selectNextDance();
    triggerDance(danceId);
  }
});

detector.on('mic-end', () => {
  console.log('\n✅ Recording ended');
  console.log(`Total beats: ${totalBeats}`);
  console.log(`Total kicks: ${totalKicks}`);
  process.exit(0);
});

detector.on('error', (data) => {
  if (data?.error?.toString().includes('sox has exited')) return;
  console.error('❌ Audio error:', data.message || data.error);
});

// Start microphone
console.log('Initializing microphone...\n');
const mic = detector.streamFromMicrophone(3600); // 1 hour

if (!mic) {
  console.error('Failed to initialize microphone');
  process.exit(1);
}

// Handle Ctrl+C
process.on('SIGINT', () => {
  console.log('\n\nStopping...');
  if (mic) mic.stop();
  if (ws) ws.close();
  setTimeout(() => process.exit(0), 500);
});

console.log(`
╔════════════════════════════════════════════════════════════╗
║  Audio-Driven Robot Dance Controller                       ║
║                                                            ║
║  Mode: Trigger dance every ${BEAT_THRESHOLD} beats                        ║
║  Robot: ${ROBOT_WS_URL.padEnd(44)}║
║  Dance interval: ${(MIN_DANCE_INTERVAL/1000).toFixed(0)}s minimum                              ║
║                                                            ║
║  Play music or clap to trigger dances!                     ║
║  Press Ctrl+C to stop                                      ║
╚════════════════════════════════════════════════════════════╝
`);
