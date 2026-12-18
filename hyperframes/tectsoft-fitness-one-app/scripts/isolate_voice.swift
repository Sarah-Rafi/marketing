// Apple's on-device voice isolation (AUSoundIsolation, the FaceTime "Voice Isolation" model) run offline on a file.
// Usage: swiftc -O scripts/isolate_voice.swift -o /tmp/isolate_voice && /tmp/isolate_voice in.wav out.wav
// Output keeps the input's length and timing: the unit's latency is rendered past the end and trimmed off the front.
import AVFoundation

let a = CommandLine.arguments
guard a.count == 3 else { print("usage: isolate_voice in.wav out.wav"); exit(2) }
let src = try AVAudioFile(forReading: URL(fileURLWithPath: a[1]))
let fmt = src.processingFormat
let engine = AVAudioEngine(), player = AVAudioPlayerNode()
let iso = AVAudioUnitEffect(audioComponentDescription: AudioComponentDescription(
    componentType: kAudioUnitType_Effect, componentSubType: 0x766f_6973 /* 'vois' */,
    componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0))
engine.attach(player); engine.attach(iso)
engine.connect(player, to: iso, format: fmt)
engine.connect(iso, to: engine.mainMixerNode, format: fmt)
let chunk: AVAudioFrameCount = 4096
try engine.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: chunk)
AudioUnitSetParameter(iso.audioUnit, 0 /* wet/dry mix % */, kAudioUnitScope_Global, 0, 100, 0)
// sound to isolate: the high quality voice model (0, macOS 15+); the default standard one (1) drops weak consonants ("can help")
guard AudioUnitSetParameter(iso.audioUnit, 1, kAudioUnitScope_Global, 0, 0, 0) == noErr else { fatalError("high quality voice model unavailable") }
try engine.start()
player.scheduleFile(src, at: nil); player.play()

let lag = AVAudioFramePosition((iso.auAudioUnit.latency * fmt.sampleRate).rounded())
let total = src.length + lag
let all = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: AVAudioFrameCount(total))!
let buf = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: chunk)!
while engine.manualRenderingSampleTime < total {
    let n = min(chunk, AVAudioFrameCount(total - engine.manualRenderingSampleTime))
    guard try engine.renderOffline(n, to: buf) == .success else { fatalError("render failed") }
    for c in 0..<Int(fmt.channelCount) {
        (all.floatChannelData![c] + Int(all.frameLength)).update(from: buf.floatChannelData![c], count: Int(buf.frameLength))
    }
    all.frameLength += buf.frameLength
}
let out = AVAudioPCMBuffer(pcmFormat: all.format, frameCapacity: AVAudioFrameCount(src.length))!
for c in 0..<Int(fmt.channelCount) { out.floatChannelData![c].update(from: all.floatChannelData![c] + Int(lag), count: Int(src.length)) }
out.frameLength = AVAudioFrameCount(src.length)
try AVAudioFile(forWriting: URL(fileURLWithPath: a[2]), settings: fmt.settings).write(from: out)
print("latency \(lag) frames")
