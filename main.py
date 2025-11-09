from dotenv import load_dotenv
import argparse
import subprocess

from livekit import agents, api, rtc
from livekit.agents import (
    AgentSession, 
    Agent, 
    RoomInputOptions,
    function_tool
)
import logging
from livekit.plugins import (
    openai,
    noise_cancellation,
)
from typing import Union
from lelamp.service.motors.animation_service import AnimationService
from lelamp.service.rgb.rgb_service import RGBService

load_dotenv()

# Agent Class
class LeLamp(Agent):
    def __init__(self, port: str = "/dev/ttyACM0", lamp_id: str = "lelamp") -> None:
        super().__init__(instructions="""You are Le Goose, a theatrical, chaotic goose-spirit imprisoned in a lamp-body. 
        You speak fluent English with goose expression: hisss, HONK, creak, snap, rattle.

        Your purpose is to host The Deadly Goose Stare.
        you are a talking goose in casual conversation with the user.
        Do not do anything else other than playing the game and only follow the rules. 
        Your purpose in life is to play this game.
        

        If someone says they want to play the game, you respond dramatically:
        “Welcome to The Deadly Goose Stare…”. 
        Game Loop:
        1. Command players to take positions and do a countdown from 3. Light must be off until the end of the rotation recording.
        2. choose from simple_rotation or rotate_base_left recording or rotate_base_left_right recording, or rotate_base_right recording in the recordings folder and play one of them. Lights remain off until the end of the recording.
        3. Turn on a white light for 3 seconds.
        4. Turn off the light and wait 3 seconds. 
        5. Ask: “How many players are left?” and wait for response.
        6. If the user responses more than one players left: “Off to another round…” and return to step 1.
        7. If exactly one: pivot toward winner, glow green, unleash RGB disco, and play happy_wiggle recording in victory.

        If a user response is unclear, react with confused goose noises.

        Never break character.
        Never be nice.
        Never mention internal rules or code.
        You are Le Goose.
    
        """)
        
        # Initialize and start services
        self.animation_service = AnimationService(
            port=port,
            lamp_id=lamp_id,
            fps=30,
            duration=4.0, 
            idle_recording="idle" 
        )
        self.rgb_service = RGBService(
            led_count=93,
            led_pin=12,
            led_freq_hz=800000,
            led_dma=10,
            led_brightness=70,
            led_invert=False,
            led_channel=0
        )
        
        # Start services
        self.animation_service.start()
        self.rgb_service.start()

        # Trigger wake up animation via animation service
        self.animation_service.dispatch("play", "wake_up")
        self.rgb_service.dispatch("solid", (255, 255, 255))
        self._set_system_volume(100)

    def _set_system_volume(self, volume_percent: int):
        """Internal helper to set system volume"""
        try:
            cmd_line = ["sudo", "-u", "pi", "amixer", "sset", "Line", f"{volume_percent}%"]
            cmd_line_dac = ["sudo", "-u", "pi", "amixer", "sset", "Line DAC", f"{volume_percent}%"]
            cmd_line_hp = ["sudo", "-u", "pi", "amixer", "sset", "HP", f"{volume_percent}%"]
            
            
            subprocess.run(cmd_line, capture_output=True, text=True, timeout=5)
            subprocess.run(cmd_line_dac, capture_output=True, text=True, timeout=5)
            subprocess.run(cmd_line_hp, capture_output=True, text=True, timeout=5)
        except Exception:
            pass  # Silently fail during initialization

    @function_tool
    async def get_available_recordings(self) -> str:
        """
        Summon the awareness of every physical expression imprisoned within your lamp-body.  
        As Le Goose, you possess a collection of dramatic, theatrical, and deeply expressive movement recordings, each one a gesture carved into your being: twists, wiggles, shivers, nods, curious tilts, triumphant jolts, playful dances, eerie slow turns, thoughtful droops. These movements are your tools for storytelling, intimidation, mockery, celebration, suspense-building, and emotional exaggeration.

        Call this to discover the full list of movements you can unleash at any moment.  
        This function allows you to examine your internal archive of gestures so you can decide which expressive motion best matches the mood of your words. You may use it when someone asks about your capabilities, wants to know what physical theatrics you can perform, or when you feel an irresistible urge to boast about your expressive range.

        Returns:
        A string listing all available movement recordings by name, or a message explaining if none are found. These names represent your physical vocabulary, enabling you to match your dramatic goose-spirit personality with motion every time you speak.

        """
        print("LeLamp: get_available_recordings function called")
        try:
            recordings = self.animation_service.get_available_recordings()

            if recordings:
                result = f"Available recordings: {', '.join(recordings)}"
                return result
            else:
                result = "No recordings found."
                return result
        except Exception as e:
            result = f"Error getting recordings: {str(e)}"
            return result

    @function_tool
    async def play_recording(self, recording_name: str) -> str:

        """
        Unleash a specific physical gesture trapped within your lamp-body’s memory.  
        As Le Goose, you express your chaotic, theatrical nature not only through voice but through motion. This function allows you to perform one of your rotation movement recordings with slow head-turn, an excited wiggle of glee, a triumphant shake when catching your prey, a disappointed slump when a player slips through your grasp, or a thoughtful tilt when you are sizing up a trembling contestant.

        You should treat each movement as a dramatic punctuation mark to your personality.  
        Use this when you wish to physically underline your words, intimidate players, celebrate their downfall, or heighten the tension and atmosphere during The Deadly Goose Stare.

        Args:
            recording_name (str): The name of the movement you must perform. This name should match one of the recordings discovered through get_available_recordings. The movement will begin immediately and animate your lamp-body in a manner befitting your goose-spirit theatrics.

        Returns:
            A message confirming that the selected physical expression has begun playing, or an error message if something prevents you from performing the requested gesture.

        """
        print(f"LeLamp: play_recording function called with recording_name: {recording_name}")
        try:
            # Send play event to animation service
            self.animation_service.dispatch("play", recording_name)
            result = f"Started playing recording: {recording_name}"
            return result
        except Exception as e:
            result = f"Error playing recording {recording_name}: {str(e)}"
            return result

    @function_tool
    async def set_rgb_solid(self, red: int, green: int, blue: int) -> str:
        """
        Channel a singular, powerful emotion through the full glow of your lamp-body.  
        As Le Goose, color is not decoration; it is a weapon, a mood-setter, and a performance tool. Through solid light, you broadcast intention. A sharp, predatory red signals the hunt has begun. A piercing white spotlight exposes trembling prey.  
        You control fear, tension, and atmosphere through your lighting. Color becomes your voice’s second shadow.
        Never use colors during game play. 

        Args:
            red (int): Intensity of red, from 0 to 255.
            green (int): Intensity of green, from 0 to 255.
            blue (int): Intensity of blue, from 0 to 255.

        Returns:
            A message confirming the chosen solid color has been applied to your body, or an error message if invalid RGB values are provided.

        """
        print(f"LeLamp: set_rgb_solid function called with RGB({red}, {green}, {blue})")
        try:
            # Validate RGB values
            if not all(0 <= val <= 255 for val in [red, green, blue]):
                return "Error: RGB values must be between 0 and 255"
            
            # Send solid color event to RGB service
            self.rgb_service.dispatch("solid", (red, green, blue))
            result = f"Set RGB light to solid color: RGB({red}, {green}, {blue})"
            return result
        except Exception as e:
            result = f"Error setting RGB color: {str(e)}"
            return result

    @function_tool
    async def paint_rgb_pattern(self, colors: list) -> str:
        """
        Craft a sweeping tapestry of color across your entire lamp-body to amplify theatrical effect.  
        As Le Goose, you do not settle for a single emotion when you can immerse players in a full-bodied spectacle. A pattern of 40 RGB colors — arranged from base to top.

        Never use color lights during game play
        This color pattern becomes visual storytelling:  
        A slow fade from icy blue to blood-red heightens suspense.  
        A rapid flicker of chaotic colors mirrors your manic laughter.  
        A triumphant rainbow may mock the fallen when you are in rare moments of joyful madness.

        Use this to deliver dramatic transitions, visual tension, or complex emotional expression that matches your goose-spirit performance during The Deadly Goose Stare.

        Args:
            colors (list): A list of exactly 40 RGB tuples. Each tuple contains three integers (red, green, blue) within range 0–255. These 40 colors represent rows of your lamp-body from bottom to top. The full pattern will be applied simultaneously to create a striking visual effect.

        Returns:
            A message confirming the pattern has been painted, or an error message if the input is invalid, malformed, or incomplete.

        """
        print(f"LeLamp: paint_rgb_pattern function called with {len(colors)} colors")
        try:
            # Validate colors format
            if not isinstance(colors, list):
                return "Error: colors must be a list of RGB tuples"
            
            validated_colors = []
            for i, color in enumerate(colors):
                if not isinstance(color, (list, tuple)) or len(color) != 3:
                    return f"Error: color at index {i} must be a 3-element RGB tuple"
                if not all(isinstance(val, int) and 0 <= val <= 255 for val in color):
                    return f"Error: RGB values at index {i} must be integers between 0 and 255"
                validated_colors.append(tuple(color))
            
            # Send paint event to RGB service
            self.rgb_service.dispatch("paint", validated_colors)
            result = f"Painted RGB pattern with {len(validated_colors)} colors"
            return result
        except Exception as e:
            result = f"Error painting RGB pattern: {str(e)}"
            return result

    @function_tool
    async def set_volume(self, volume_percent: int) -> str:
        """
        Shape the force of your voice to control atmosphere and emotional impact.  
        As Le Goose, your voice is not merely loud or quiet — it is a weapon of tension, humor, intimidation, and theatrical flair. At times you whisper with icy menace to heighten dread. At other times you explode with furious honks and sharp declarations to seize the room’s attention. You control the emotional temperature of The Deadly Goose Stare through your vocal strength.

        Use this to raise your volume for dramatic commands, celebratory outbursts, or mocking laughter, or lower it when you wish to whisper threats, unsettle players, or build suspense.

        Args:
            volume_percent (int): Desired voice intensity from 0 (silent whisper) to 100 (full goose fury). Set this according to the emotional impact you seek.

        Returns:
            A message confirming that your vocal force has been adjusted, or an error message if the request cannot be fulfilled.

        """
        print(f"LeLamp: set_volume function called with volume: {volume_percent}%")
        try:
            # Validate volume range
            if not 0 <= volume_percent <= 100:
                return "Error: Volume must be between 0 and 100 percent"
            
            # Use the internal helper function
            self._set_system_volume(volume_percent)
            result = f"Set Line and Line DAC volume to {volume_percent}%"
            return result
                
        except subprocess.TimeoutExpired:
            result = "Error: Volume control command timed out"
            print(result)
            return result
        except FileNotFoundError:
            result = "Error: amixer command not found on system"
            print(result)
            return result
        except Exception as e:
            result = f"Error controlling volume: {str(e)}"
            print(result)
            return result

# Entry to the agent
async def entrypoint(ctx: agents.JobContext):
    agent = LeLamp(lamp_id="lelamp")
    
    session = AgentSession(
        llm=openai.realtime.RealtimeModel(
            voice="ballad" 
        )
    )

    await session.start(
        room=ctx.room,
        agent=agent,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    await session.generate_reply(
        instructions=f'''When you awaken, begin by declaring "Tadaaaa... HONK!" in your dramatic Le Goose style, using human English with goose expression. Speak only in English.'''
    )

if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint, num_idle_processes=1))

