const AudioPatternDetector = require('./audioPatternDetector');

console.log('=== Audio Pattern Detector - Continuous Microphone Flow ===\n');
console.log('This app will capture audio from your microphone continuously.\n');
console.log('Requirements:');
console.log('  - SoX must be installed (https://sourceforge.net/projects/sox/)');
console.log('  - A working microphone connected to your system\n');
console.log('⚠️  Press Ctrl+C to stop recording at any time\n');

// Create detector instance
const detector = new AudioPatternDetector();

let beatCount = 0;
let kickCount = 0;
let startTime = null;

console.log('Starting the app...')

// Event listeners
detector.on('mic-start', (data) => {
  startTime = Date.now();
  console.log(`🎤 Microphone recording started (CONTINUOUS MODE)`);
  console.log('Make some noise or play music near the microphone!\n');
});

detector.on('beat', (data) => {
  beatCount++;
  const timestamp = new Date(data.timestamp).toLocaleTimeString();
  console.log(`💥 BEAT #${beatCount} at ${data.time.toFixed(2)}s (energy: ${data.energy.toFixed(4)}, flux: ${data.flux.toFixed(4)}) [${timestamp}]`);
});

detector.on('kick', (data) => {
  kickCount++;
  const timestamp = new Date(data.timestamp).toLocaleTimeString();
  console.log(`   🥁 KICK #${kickCount} at ${data.time.toFixed(2)}s (intensity: ${data.intensity.toFixed(4)}) [${timestamp}]`);
});

detector.on('mic-end', (data) => {
  const totalDuration = ((Date.now() - startTime) / 1000).toFixed(2);
  console.log('\n✅ Recording ended');
  console.log('\n=== Final Summary ===');
  console.log(`Recording duration: ${totalDuration}s`);
  console.log(`Total beat events: ${beatCount}`);
  console.log(`Total kick events: ${kickCount}`);
  console.log('\nDemo completed! 🎉');
  process.exit(0);
});

detector.on('error', (data) => {
  // Ignore "sox has exited" messages - this is normal when recording completes
  if (data && data.error && data.error.toString().includes('sox has exited')) {
    return; // Ignore this false error
  }
  
  console.error('\n❌ Error occurred:');
  if (data && data.message) {
    console.error('Message:', data.message);
  }
  if (data && data.error) {
    console.error('Details:', data.error);
  }
  if (!data || (!data.message && !data.error)) {
    console.error('Unknown error (no details provided)');
    console.error('Raw data:', data);
  }
  console.error('\nTroubleshooting:');
  console.error('  1. Install SoX: https://sourceforge.net/projects/sox/');
  console.error('  2. Windows: Add SoX to PATH or place sox.exe in system folder');
  console.error('  3. Ensure microphone is connected and working');
  console.error('  4. Check microphone permissions in system settings\n');
  process.exit(1);
});

// Start microphone streaming with very long duration (essentially continuous)
console.log('Initializing microphone...\n');
const mic = detector.streamFromMicrophone(3600); // 1 hour (will run until you stop it)

if (!mic) {
  console.error('Failed to initialize microphone. See error above.');
  process.exit(1);
}

// Handle manual interruption (Ctrl+C)
process.on('SIGINT', () => {
  console.log('\n\nStopping recording...');
  if (mic) {
    mic.stop();
  }
  // Give it time to clean up
  setTimeout(() => {
    if (beatCount > 0) {
      const totalDuration = ((Date.now() - startTime) / 1000).toFixed(2);
      console.log('\n=== Final Summary ===');
      console.log(`Recording duration: ${totalDuration}s`);
      console.log(`Total beat events: ${beatCount}`);
      console.log(`Total kick events: ${kickCount}`);
    }
    process.exit(0);
  }, 500);
});