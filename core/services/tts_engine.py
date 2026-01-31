import edge_tts
import asyncio

async def _generate_audio_async(text, output_path):
    # AriaNeural is a very natural sounding voice
    communicate = edge_tts.Communicate(text, "en-US-AriaNeural")
    await communicate.save(output_path)

def generate_audio_file(text, output_path):
    # Run async function in sync environment
    asyncio.run(_generate_audio_async(text, output_path))
    return output_path