import AppKit
import Quartz
import objc
import math
import os
import sys
import threading
import queue
import subprocess
from PyObjCTools import AppHelper

# --- CONFIGURATION ---
ORB_SIZE = 90
DOCK_MARGIN = 20
EYE_WIDTH = 18
EYE_HEIGHT = 28
PUPIL_MOVEMENT_RANGE = 6.0
BUBBLE_WIDTH = 300

AUDIO_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio.py")
PYTHON = sys.executable

UI_QUEUE = queue.Queue()


def bg_run_listen():
    result = subprocess.run(
        [PYTHON, AUDIO_SCRIPT, "listen"],
        capture_output=True, text=True
    )
    for line in result.stdout.splitlines():
        if line.startswith("RESULT:"):
            UI_QUEUE.put(("listen_done", line.replace("RESULT:", "").strip()))
            return
    UI_QUEUE.put(("listen_done", None))


def bg_run_transcribe(audio_path):
    if not audio_path or not os.path.exists(audio_path):
        UI_QUEUE.put(("transcribe_done", "I could not find the audio file."))
        return
    try:
        result = subprocess.run(
            [PYTHON, AUDIO_SCRIPT, "transcribe", audio_path],
            capture_output=True, text=True,
            timeout=60
        )
        for line in result.stdout.splitlines():
            if line.startswith("RESULT:"):
                result_path = line.replace("RESULT:", "").strip()
                # ✅ Actually read the file contents
                with open(result_path, "r") as f:
                    transcript = f.read().strip()
                print(f"[Transcribe] Got: {transcript}")
                UI_QUEUE.put(("transcribe_done", transcript))
                return
        UI_QUEUE.put(("transcribe_done", "Sorry, I could not understand that."))
    except subprocess.TimeoutExpired:
        UI_QUEUE.put(("transcribe_done", "Transcription timed out."))
    except Exception as e:
        print(f"[Transcribe error]: {e}")
        UI_QUEUE.put(("transcribe_done", "Transcription error."))



def bg_run_speak(text):
    # ✅ shell=True so 'say' works correctly from subprocess env
    subprocess.run(f'say "{text}"', shell=True)
    UI_QUEUE.put(("speak_done", None))


def build_response(transcript):
    """
    Your LLM goes here later.
    For now returns a simple echo response.
    """
    if not transcript or len(transcript.strip()) < 2:
        return "I did not catch that. Please try again."
    return f"You said: {transcript}"


class ChatBubble(AppKit.NSWindow):
    def init_with_text(self, text, parent_frame):
        width = BUBBLE_WIDTH
        height = 80
        x = parent_frame.origin.x + (ORB_SIZE - width) / 2
        y = parent_frame.origin.y + ORB_SIZE + 10

        rect = AppKit.NSMakeRect(x, y, width, height)
        self = objc.super(ChatBubble, self).initWithContentRect_styleMask_backing_defer_(
            rect, AppKit.NSWindowStyleMaskBorderless, 2, False
        )
        self.setBackgroundColor_(AppKit.NSColor.blackColor().colorWithAlphaComponent_(0.82))
        self.setOpaque_(False)
        self.setLevel_(AppKit.NSFloatingWindowLevel)
        self.contentView().setWantsLayer_(True)
        self.contentView().layer().setCornerRadius_(16)

        lbl = AppKit.NSTextField.alloc().initWithFrame_(
            AppKit.NSMakeRect(15, 10, width - 30, height - 20)
        )
        lbl.setStringValue_(text)
        lbl.setTextColor_(AppKit.NSColor.whiteColor())
        lbl.setBezeled_(False)
        lbl.setDrawsBackground_(False)
        lbl.setEditable_(False)
        lbl.setFont_(AppKit.NSFont.systemFontOfSize_(14))
        lbl.cell().setWraps_(True)
        lbl.cell().setLineBreakMode_(AppKit.NSLineBreakByWordWrapping)
        self.contentView().addSubview_(lbl)
        return self


class JarvisOrbView(AppKit.NSView):

    def initWithFrame_(self, frame):
        self = objc.super(JarvisOrbView, self).initWithFrame_(frame)
        if self:
            self.setWantsLayer_(True)
            self.layer().setCornerRadius_(ORB_SIZE / 2)
            self.layer().setMasksToBounds_(False)

            self.glow_layer = Quartz.CALayer.layer()
            glow_size = ORB_SIZE + 40
            self.glow_layer.setFrame_(AppKit.NSMakeRect(-20, -20, glow_size, glow_size))
            self.glow_layer.setCornerRadius_(glow_size / 2)
            self.glow_layer.setBackgroundColor_(
                AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0, 0.0, 0.6, 0.0).CGColor()
            )
            self.glow_layer.setShadowColor_(
                AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0, 0.0, 0.5, 1.0).CGColor()
            )
            self.glow_layer.setShadowRadius_(22)
            self.glow_layer.setShadowOpacity_(0.75)
            self.glow_layer.setShadowOffset_(AppKit.NSMakeSize(0, 0))
            self.layer().addSublayer_(self.glow_layer)

            self.gradient_layer = Quartz.CAGradientLayer.layer()
            self.gradient_layer.setFrame_(self.bounds())
            self.gradient_layer.setCornerRadius_(ORB_SIZE / 2)
            self.gradient_layer.setMasksToBounds_(True)
            self.gradient_layer.setStartPoint_(AppKit.NSMakePoint(0.0, 1.0))
            self.gradient_layer.setEndPoint_(AppKit.NSMakePoint(1.0, 0.0))
            self.layer().addSublayer_(self.gradient_layer)

            self.shine_layer = Quartz.CAGradientLayer.layer()
            shine_h = ORB_SIZE * 0.45
            self.shine_layer.setFrame_(
                AppKit.NSMakeRect(ORB_SIZE * 0.1, ORB_SIZE * 0.52, ORB_SIZE * 0.8, shine_h)
            )
            self.shine_layer.setCornerRadius_(shine_h / 2)
            self.shine_layer.setMasksToBounds_(True)
            self.shine_layer.setColors_([
                AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0, 1.0, 1.0, 0.35).CGColor(),
                AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0, 1.0, 1.0, 0.0).CGColor()
            ])
            self.shine_layer.setStartPoint_(AppKit.NSMakePoint(0.5, 1.0))
            self.shine_layer.setEndPoint_(AppKit.NSMakePoint(0.5, 0.0))
            self.layer().addSublayer_(self.shine_layer)

            self.set_color("pink")

            self.left_eye  = self._create_eye()
            self.right_eye = self._create_eye()
            self.left_origin  = AppKit.NSMakePoint(ORB_SIZE * 0.35, ORB_SIZE * 0.50)
            self.right_origin = AppKit.NSMakePoint(ORB_SIZE * 0.65, ORB_SIZE * 0.50)
            self.left_eye.setPosition_(self.left_origin)
            self.right_eye.setPosition_(self.right_origin)
            self.layer().addSublayer_(self.left_eye)
            self.layer().addSublayer_(self.right_eye)

            self.controller = None

            self._global_monitor = AppKit.NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(
                AppKit.NSEventMaskMouseMoved, self._on_mouse_move
            )
            self._local_monitor = AppKit.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
                AppKit.NSEventMaskMouseMoved,
                lambda e: (self._on_mouse_move(e), e)[1]
            )

        return self

    def _create_eye(self):
        eye = Quartz.CALayer.layer()
        eye.setBounds_(AppKit.NSMakeRect(0, 0, EYE_WIDTH, EYE_HEIGHT))
        eye.setBackgroundColor_(AppKit.NSColor.whiteColor().CGColor())
        eye.setCornerRadius_(EYE_WIDTH / 2)
        eye.setShadowColor_(AppKit.NSColor.blackColor().CGColor())
        eye.setShadowRadius_(3)
        eye.setShadowOpacity_(0.3)
        eye.setShadowOffset_(AppKit.NSMakeSize(0, -1))
        return eye

    def set_color(self, color_name):
        hot_pink     = AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0,  0.15, 0.55, 1.0).CGColor()
        violet       = AppKit.NSColor.colorWithRed_green_blue_alpha_(0.75, 0.0,  0.9,  1.0).CGColor()
        deep_purple  = AppKit.NSColor.colorWithRed_green_blue_alpha_(0.35, 0.0,  0.75, 1.0).CGColor()
        green_bright = AppKit.NSColor.colorWithRed_green_blue_alpha_(0.0,  0.9,  0.4,  1.0).CGColor()
        green_dark   = AppKit.NSColor.colorWithRed_green_blue_alpha_(0.0,  0.55, 0.2,  1.0).CGColor()
        cyan         = AppKit.NSColor.colorWithRed_green_blue_alpha_(0.0,  0.85, 1.0,  1.0).CGColor()
        blue         = AppKit.NSColor.colorWithRed_green_blue_alpha_(0.0,  0.3,  1.0,  1.0).CGColor()

        Quartz.CATransaction.begin()
        Quartz.CATransaction.setAnimationDuration_(0.5)
        if color_name == "pink":
            self.gradient_layer.setColors_([hot_pink, violet, deep_purple])
            self.glow_layer.setShadowColor_(hot_pink)
        elif color_name == "green":
            self.gradient_layer.setColors_([green_bright, green_dark, green_dark])
            self.glow_layer.setShadowColor_(green_bright)
        elif color_name == "blue":
            self.gradient_layer.setColors_([cyan, blue, deep_purple])
            self.glow_layer.setShadowColor_(cyan)
        Quartz.CATransaction.commit()

    def _on_mouse_move(self, event):
        screen_pt = AppKit.NSEvent.mouseLocation()
        win_frame = self.window().frame()
        win_pt = AppKit.NSMakePoint(
            screen_pt.x - win_frame.origin.x,
            screen_pt.y - win_frame.origin.y
        )
        view_pt = self.convertPoint_fromView_(win_pt, None)
        dx = view_pt.x - ORB_SIZE / 2
        dy = view_pt.y - ORB_SIZE / 2
        angle = math.atan2(dy, dx)
        move_dist = min(math.sqrt(dx*dx + dy*dy) / 20.0, PUPIL_MOVEMENT_RANGE)

        Quartz.CATransaction.begin()
        Quartz.CATransaction.setAnimationDuration_(0.1)
        self.left_eye.setPosition_(AppKit.NSMakePoint(
            self.left_origin.x + move_dist * math.cos(angle),
            self.left_origin.y + move_dist * math.sin(angle)
        ))
        self.right_eye.setPosition_(AppKit.NSMakePoint(
            self.right_origin.x + move_dist * math.cos(angle),
            self.right_origin.y + move_dist * math.sin(angle)
        ))
        Quartz.CATransaction.commit()

    def dealloc(self):
        if self._global_monitor:
            AppKit.NSEvent.removeMonitor_(self._global_monitor)
        if self._local_monitor:
            AppKit.NSEvent.removeMonitor_(self._local_monitor)
        objc.super(JarvisOrbView, self).dealloc()

    def mouseDown_(self, event):
        self.window().performWindowDragWithEvent_(event)

    def mouseUp_(self, event):
        if event.clickCount() == 2 and self.controller:
            self.controller.toggle_dock()


class JarvisController(AppKit.NSObject):

    def init(self):
        self = objc.super(JarvisController, self).init()
        self.is_processing = False
        self.chat_window = None
        self.is_collapsed = False
        self._response_text = ""
        self._old_bubbles = []

        rect = AppKit.NSMakeRect(100, 100, ORB_SIZE, ORB_SIZE)
        self.window = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            rect, AppKit.NSWindowStyleMaskBorderless, 2, False
        )
        self.window.setLevel_(AppKit.NSFloatingWindowLevel)
        self.window.setBackgroundColor_(AppKit.NSColor.clearColor())
        self.window.setOpaque_(False)
        self.window.setMovable_(False)
        self.window.setHasShadow_(False)

        self.orb_view = JarvisOrbView.alloc().initWithFrame_(rect)
        self.orb_view.controller = self
        self.window.setContentView_(self.orb_view)

        self.click_monitor = AppKit.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            AppKit.NSEventMaskLeftMouseDown, self.handle_click
        )

        self._poll_timer = AppKit.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.1, self, objc.selector(self.pollQueue_, signature=b'v@:@'), None, True
        )

        return self

    def show(self):
        self.window.makeKeyAndOrderFront_(None)

    def handle_click(self, event):
        if event.window() == self.window and not self.is_processing:
            self.is_processing = True
            self.orb_view.set_color("green")
            self._show_bubble("Listening...")
            print("[Jarvis] Listening...")
            threading.Thread(target=bg_run_listen, daemon=True).start()
            return None
        return event

    def pollQueue_(self, timer):
        try:
            while True:
                msg, data = UI_QUEUE.get_nowait()

                if msg == "listen_done":
                    print(f"[Jarvis] Got audio: {data}")
                    self.orb_view.set_color("blue")
                    self._show_bubble("Thinking...")
                    print("[Jarvis] Transcribing...")
                    # ✅ Transcribe in background subprocess — no threads with logic
                    threading.Thread(
                        target=bg_run_transcribe,
                        args=(data,),
                        daemon=True
                    ).start()

                elif msg == "transcribe_done":
                    transcript = data
                    print(f"[Jarvis] Heard: {transcript}")
                    self._response_text = build_response(transcript)
                    self._show_bubble(self._response_text)
                    self.orb_view.set_color("pink")
                    print(f"[Jarvis] Speaking: {self._response_text}")
                    threading.Thread(
                        target=bg_run_speak,
                        args=(self._response_text,),
                        daemon=True
                    ).start()

                elif msg == "speak_done":
                    self._close_bubble()
                    self.orb_view.set_color("pink")
                    self.is_processing = False
                    print("[Jarvis] Done.")

        except queue.Empty:
            pass

    def _show_bubble(self, text):
        if self.chat_window:
            self.chat_window.orderOut_(None)
            self._old_bubbles.append(self.chat_window)
            self.chat_window = None
        self.chat_window = ChatBubble.alloc().init_with_text(text, self.window.frame())
        self.chat_window.makeKeyAndOrderFront_(None)

    def _close_bubble(self):
        if self.chat_window:
            self.chat_window.orderOut_(None)
            self._old_bubbles.append(self.chat_window)
            self.chat_window = None
        self._old_bubbles = []

    def toggle_dock(self):
        screen = self.window.screen().frame()
        if not self.is_collapsed:
            new_origin = AppKit.NSMakePoint(DOCK_MARGIN, DOCK_MARGIN)
            self.is_collapsed = True
        else:
            new_origin = AppKit.NSMakePoint(screen.size.width / 2, screen.size.height / 2)
            self.is_collapsed = False

        AppKit.NSAnimationContext.runAnimationGroup_completionHandler_(
            lambda ctx: (
                ctx.setDuration_(0.3),
                self.window.animator().setFrameOrigin_(new_origin)
            ),
            None
        )


if __name__ == "__main__":
    app = AppKit.NSApplication.sharedApplication()
    app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)

    controller = JarvisController.alloc().init()
    controller.show()

    AppKit.NSApp.activateIgnoringOtherApps_(True)
    print("Jarvis Online. Click the orb to speak.")
    app.run()
