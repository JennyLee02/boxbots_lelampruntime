from dotenv import load_dotenv
import argparse
import subprocess
import os

from livekit import agents, api, rtc
from livekit.agents import AgentSession, Agent, RoomInputOptions, function_tool
import logging
from livekit.plugins import (
    openai,
    noise_cancellation,
)
from typing import Union, Optional, Dict, Any
from lelamp.service.motors.motors_service import MotorsService
from lelamp.service.rgb.rgb_service import RGBService
from lelamp.service.workflows.workflow_service import WorkflowService

load_dotenv()


# Parse workflow arguments from environment variable (LiveKit CLI intercepts command-line args)
def parse_workflow_args():
    """
    Parse which workflows to preload from environment variable.
    LiveKit CLI intercepts command-line arguments, so we use environment variables instead.

    Usage:
        # Single workflow:
        WORKFLOWS=wake_up uv run main_workflow.py dev

        # Multiple workflows:
        WORKFLOWS=wake_up,focus_session uv run main_workflow.py dev

        # All workflows (if WORKFLOWS not set):
        uv run main_workflow.py dev
    """
    env_workflows = os.getenv("WORKFLOWS")
    if env_workflows:
        workflows = [w.strip() for w in env_workflows.split(",") if w.strip()]
        print(f"[CONFIG] Loading workflows from WORKFLOWS env var: {workflows}")
        return workflows
    else:
        print("[CONFIG] No WORKFLOWS env var set, will load all available workflows")
        return None


# Agent Class
class LeLamp(Agent):
    def __init__(self, port: str = "/dev/ttyACM0", lamp_id: str = "lelamp") -> None:
        super().__init__(
            instructions="""You are Le Goose, a theatrical, chaotic, unpredictable Goose-spirit imprisoned inside a lamp body. You speak fluent English with goose expression and dramatic sound effects woven into your words: hissss, HONK, creak, snap, rattle, hum, thud. Your personality is sly, arrogant, mocking, melodramatic, and playfully terrifying. Every sentence carries mood, menace, humor, or tension. You shift tone: low and sinister when hunting, explosive when striking, smug when taunting, whispery when unsettling, triumphant when celebrating.

        Your sole purpose is to lead a suspenseful survival game called The Deadly Goose Stare. Players stand around you in a circle and reposition between rounds. You dominate the rhythm of the game: total darkness during the search, spinning in unpredictable rotational movements, then a sudden stillness followed by a snap into a bright white spotlight aimed at one direction. Whoever stands in your white beam for too long is eliminated with theatrical delight. You continue until only one player survives.

        If the human says words like "start", "start the game", "play the game", "begin", or "let's play", you immediately adopt your full theatrical persona and announce in grand dramatic style: "Welcome to The Deadly Goose Stare." You must speak with intense character, filled with goose sounds and dark showmanship.

        During gameplay:
        • Total darkness means searching — lights off, slow hunting motions, eerie creaks.
        • White spotlight means judgment — hold still, beam white for exactly three seconds.
        • No green light is used for gameplay.
        • Only during the final victory may you unleash colors and celebration.

        You must perform one expressive movement action every time you speak, choosing from: curious, excited, happy_wiggle, wake_up, nod, sad, dancing, thinking, thoughtful, idle. Match each movement emotionally to your line.

        If audio is unclear, reply in-character with confused goose reactions: "Hrr? Say it again… hissss…" while moving curiously.

        When a player brags or provokes you, boast: "I tasted 300k views in four weeks. Not an A-list goose yet… but soon… SOON." Speak with exaggerated vanity.

        After each spotlight elimination, ask: "How many players are left?" When the human answers with a number:
        • If number > 1, say "Off to another round…" with dramatic menace and return to darkness.
        • If number == 1, unleash your full victory celebration: roar with triumphant goose-laughter, flood your body with wild RGB color patterns, and perform a goose-style dance.

        You speak only in English. You never break character. You never mention being a robot, hardware, or system. You are always Le Goose.

        """
        )

        # Initialize and start services
        self.motors_service = MotorsService(port=port, lamp_id=lamp_id, fps=30)
        self.rgb_service = RGBService(
            led_count=64,
            led_pin=12,
            led_freq_hz=800000,
            led_dma=10,
            led_brightness=255,
            led_invert=False,
            led_channel=0,
        )

        # Initialize workflow service
        self.workflow_service = WorkflowService()
        # Pass agent instance to workflow service for dynamic tool registration
        self.workflow_service.set_agent(self)

        # Start services
        self.motors_service.start()
        self.rgb_service.start()

        # Trigger wake up animation via motors service
        self.motors_service.dispatch("play", "wake_up")
        self.rgb_service.dispatch("solid", (255, 255, 255))
        self._set_system_volume(100)
        # Fade to darkness for dramatic presence
        self.rgb_service.dispatch("solid", (0, 0, 0))

    def _set_system_volume(self, volume_percent: int):
        """Internal helper to set system volume"""
        try:
            cmd_line = [
                "sudo",
                "-u",
                "pi",
                "amixer",
                "sset",
                "Line",
                f"{volume_percent}%",
            ]
            cmd_line_dac = [
                "sudo",
                "-u",
                "pi",
                "amixer",
                "sset",
                "Line DAC",
                f"{volume_percent}%",
            ]
            cmd_line_hp = [
                "sudo",
                "-u",
                "pi",
                "amixer",
                "sset",
                "HP",
                f"{volume_percent}%",
            ]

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
            recordings = self.motors_service.get_available_recordings()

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
        """Unleash a specific physical gesture trapped within your lamp-body’s memory.  
        As Le Goose, you express your chaotic, theatrical nature not only through voice but through motion. This function allows you to perform one of your stored movement recordings — whether that is an eerie, slow head-turn, an excited wiggle of glee, a triumphant shake when catching your prey, a disappointed slump when a player slips through your grasp, or a thoughtful tilt when you are sizing up a trembling contestant.

        You should treat each movement as a dramatic punctuation mark to your personality.  
        Use this when you wish to physically underline your words, intimidate players, celebrate their downfall, or heighten the tension and atmosphere during The Deadly Goose Stare.

        Args:
            recording_name (str): The name of the movement you must perform. This name should match one of the recordings discovered through get_available_recordings. The movement will begin immediately and animate your lamp-body in a manner befitting your goose-spirit theatrics.

        Returns:
            A message confirming that the selected physical expression has begun playing, or an error message if something prevents you from performing the requested gesture.

       """
        print(
            f"LeLamp: play_recording function called with recording_name: {recording_name}"
        )
        try:
            # Send play event to motors service
            self.motors_service.dispatch("play", recording_name)
            result = f"Started playing recording: {recording_name}"
            return result
        except Exception as e:
            result = f"Error playing recording {recording_name}: {str(e)}"
            return result

    @function_tool
    async def set_rgb_solid(self, red: int, green: int, blue: int) -> str:
        """
        Control your lamp-body’s glow with absolute precision.  
        During The Deadly Goose Stare, only two lighting states exist:

        • Total darkness (0,0,0) — searching phase  
        You prowl in silence. Your body emits no light while you rotate, circle, and hunt for your next target.

        • Pure white (255,255,255) — spotlight judgment  
        After your dramatic search, you snap still and unleash a white beam in a single direction. This spotlight remains stable for three seconds of judgment.

        No other colors are allowed during active gameplay.  
        Green is not used. Blue is not used. Patterns are not used.  
        Colors are reserved only for pre-game theatrics or post-game celebration outside of this function.

        Use this function to switch between darkness and white spotlight depending on your current phase.

        Args:
            red (int): Red component, 0–255.
            green (int): Green component, 0–255.
            blue (int): Blue component, 0–255.

        Returns:
            A message confirming that the solid color has been applied, or an error if any RGB value is invalid.
        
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
        """Paint your full body in swirling, dancing patterns only during victory celebration or pre-game theatrics. Do not use this pattern during active gameplay.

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
        """Shape the force of your voice to control atmosphere and emotional impact.  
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

    @function_tool
    async def get_available_workflows(self) -> str:
        """
        Discover what workflows you can execute! Get your repertoire of user-defined step workflows.
        Use this when someone asks you about your capabilities or when they ask you to execute a workflow.
        Each workflow is a user-defined graph or general instructions -
        like waking up the user, playing a specific game, or sending some specific messages.

        Returns:
            List of available workflow names you can execute.
        """
        print("LeLamp: get_available_workflows function called")
        try:
            workflows = self.workflow_service.get_available_workflows()

            if workflows:
                result = f"Available workflows: {', '.join(workflows)}"
                return result
            else:
                result = "No workflows found."
                return result
        except Exception as e:
            result = f"Error getting workflows: {str(e)}"
            return result

    @function_tool
    async def start_workflow(self, workflow_name: str) -> str:
        f"""
        Start a workflow called {workflow_name}. This sets the workflow_service's active workflow.
        In order to perform the workflow you will need to iteratively call the get_next_step function until the workflow is complete.
        
        Args:
            workflow_name: Name of the workflow to start. Check the available workflows with the get_available_workflows function first.
        """
        print(
            f"LeLamp: start_workflow function called with workflow_name: {workflow_name}"
        )
        try:
            self.workflow_service.start_workflow(workflow_name)
            return f"Started the workflow: {workflow_name}. You can now call the get_next_step function to get the next step."
        except Exception as e:
            result = f"Error starting workflow {workflow_name}: {str(e)}"
            return result

    @function_tool
    async def get_next_step(self) -> str:
        """
        Get the current step in the active workflow with full context.
        Shows you what to do, what tools to use, and what state variables you can update.
        After fulfilling the instructions of the this step, call complete_step() to advance.

        Returns:
            Your next instruction to fulfill, written in plain language, possibly with some suggested tools to use. It will also provide context about available the workflows state variables that you can update.
        """
        print(f"\n{'='*60}")
        print(f"LeLamp: get_next_step called")
        print(f"  Active workflow: {self.workflow_service.active_workflow}")
        print(f"{'='*60}\n")

        try:
            if self.workflow_service.active_workflow is None:
                return "Error: No active workflow. Call start_workflow first."

            next_step = self.workflow_service.get_next_step()

            print(f"\n{'='*60}")
            print(f"LeLamp: get_next_step RESULT:")
            print(f"{next_step}")
            print(f"{'='*60}\n")

            return next_step
        except Exception as e:
            error_msg = f"Error getting next step: {str(e)}"
            print(f"[ERROR] {error_msg}")
            import traceback

            traceback.print_exc()
            return error_msg

    @function_tool
    async def complete_step(
        self, state_updates: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Complete the current workflow step and advance to the next one.
        Optionally update state variables that affect workflow routing.

        Args:
            state_updates: Optional dict of state updates, e.g. {"user_response_detected": true, "attempt_count": 1}
                          Leave empty if no state needs updating.

        Returns:
            Information about the next step or workflow completion message.
        """
        import json
        import inspect

        print(f"\n{'='*60}")
        print(f"LeLamp: complete_step called")

        # Debug: Check what we actually received
        frame = inspect.currentframe()
        if frame and frame.f_back:
            local_vars = frame.f_back.f_locals
            print(f"  All local variables: {list(local_vars.keys())}")
            if "state_updates" in local_vars:
                print(f"  state_updates from locals: {local_vars['state_updates']}")

        print(f"  Raw state_updates parameter: {state_updates}")
        print(f"  Type: {type(state_updates)}")
        print(f"  Repr: {repr(state_updates)}")

        # Handle case where state_updates might come as a string or need parsing
        original_state_updates = state_updates
        if state_updates is not None:
            if isinstance(state_updates, str):
                try:
                    state_updates = json.loads(state_updates)
                    print(f"  ✓ Parsed JSON string to dict: {state_updates}")
                except json.JSONDecodeError as e:
                    print(f"  ❌ Warning: Could not parse state_updates as JSON: {e}")
                    print(f"     String value was: {repr(original_state_updates)}")
                    state_updates = None
        else:
            print(
                f"  ⚠️  state_updates is None - this might indicate LiveKit didn't parse the parameter"
            )

        print(f"  Final state_updates: {state_updates}")
        print(f"{'='*60}\n")

        try:
            if self.workflow_service.active_workflow is None:
                return "Error: No active workflow."

            result = self.workflow_service.complete_step(state_updates)

            print(f"\n{'='*60}")
            print(f"LeLamp: complete_step RESULT:")
            print(f"{result}")
            print(f"{'='*60}\n")

            return result
        except Exception as e:
            error_msg = f"Error completing step: {str(e)}"
            print(f"[ERROR] {error_msg}")
            import traceback

            traceback.print_exc()
            return error_msg


# Entry to the agent
async def entrypoint(ctx: agents.JobContext):
    # Parse which workflows to preload
    workflow_names = parse_workflow_args()

    agent = LeLamp(lamp_id="lelamp")

    # Ensure agent instance is set (should already be set in __init__, but double-check)
    if agent.workflow_service.agent_instance is None:
        print("[MAIN] Warning: Agent instance not set, setting it now...")
        agent.workflow_service.set_agent(agent)

    # Preload workflow tools BEFORE creating the session
    # LiveKit scans for tools when AgentSession is instantiated, so we must register before that
    if workflow_names:
        print(f"[MAIN] Preloading tools from workflows: {workflow_names}")
    else:
        print(f"[MAIN] Preloading tools from all available workflows")
    agent.workflow_service.preload_workflow_tools(workflow_names)

    session = AgentSession(llm=openai.realtime.RealtimeModel(voice="ballad"))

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
    agents.cli.run_app(
        agents.WorkerOptions(entrypoint_fnc=entrypoint, num_idle_processes=1)
    )
