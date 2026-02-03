import edge_tts
import os
import uuid

class TTSService:
    def __init__(self):
        self.voice = "en-US-AndrewNeural" 

    async def generate_audio(self, text: str, output_folder: str) -> str:
        """
        Generates audio and saves it to the specific session folder.
        Returns the filename (not full path).
        """
        filename = f"{uuid.uuid4()}.mp3"
        output_path = os.path.join(output_folder, filename)
        
        communicate = edge_tts.Communicate(text, self.voice)
        await communicate.save(output_path)
        
        return filename