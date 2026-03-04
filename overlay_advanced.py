import AppKit
import Quartz
import objc
import math

# --- CONFIGURATION ---
WIDGET_SIZE = 80
TRANSCRIPT_WIDTH = 300
TRANSCRIPT_HEIGHT = 100


class TranscriptWindow(AppKit.NSWindow):
    def init(self):
        rect = AppKit.NSMakeRect(0, 0, TRANSCRIPT_WIDTH, TRANSCRIPT_HEIGHT)
        style = AppKit.NSWindowStyleMaskBorderless

        self = objc.super(TranscriptWindow, self).initWithContentRect_styleMask_backing_defer_(
            rect, style, 2, False
        )
        if self is None:
            return None

        self.setLevel_(AppKit.NSFloatingWindowLevel)
        self.setBackgroundColor_(AppKit.NSColor.blackColor().colorWithAlphaComponent_(0.6))
        self.setOpaque_(False)

        self._label = AppKit.NSTextField.alloc().initWithFrame_(
            AppKit.NSMakeRect(10, 10, TRANSCRIPT_WIDTH - 20, TRANSCRIPT_HEIGHT - 20)
        )
        self._label.setBezeled_(False)
        self._label.setDrawsBackground_(False)
        self._label.setEditable_(False)
        self._label.setTextColor_(AppKit.NSColor.whiteColor())
        self._label.setFont_(AppKit.NSFont.systemFontOfSize_(14))
        self._label.setStringValue_("Jarvis: Waiting for input...")

        self.setContentView_(self._label)

        # Apply rounded corners to the window's content layer
        self.contentView().setWantsLayer_(True)
        self.contentView().layer().setCornerRadius_(12.0)
        self.contentView().layer().setMasksToBounds_(True)

        return self

    def update_text(self, text):
        self._label.setStringValue_(text)


class JarvisWidget(AppKit.NSWindow):
    def init(self):
        rect = AppKit.NSMakeRect(100, 100, WIDGET_SIZE, WIDGET_SIZE)
        style = AppKit.NSWindowStyleMaskBorderless

        self = objc.super(JarvisWidget, self).initWithContentRect_styleMask_backing_defer_(
            rect, style, 2, False
        )
        if self is None:
            return None

        self.setLevel_(AppKit.NSFloatingWindowLevel + 1)
        self.setBackgroundColor_(AppKit.NSColor.clearColor())
        self.setOpaque_(False)
        self.setMovableByWindowBackground_(True)

        # --- Build the orb view ---
        orb_frame = AppKit.NSMakeRect(0, 0, WIDGET_SIZE, WIDGET_SIZE)
        self._orb_view = AppKit.NSView.alloc().initWithFrame_(orb_frame)
        self._orb_view.setWantsLayer_(True)

        orb_layer = self._orb_view.layer()
        orb_layer.setCornerRadius_(WIDGET_SIZE / 2)
        orb_layer.setBackgroundColor_(AppKit.NSColor.blackColor().CGColor())
        orb_layer.setBorderWidth_(2.0)
        orb_layer.setBorderColor_(AppKit.NSColor.cyanColor().CGColor())

        # --- Pupil layer ---
        self._pupil_size = 20
        self._pupil_layer = Quartz.CALayer.layer()
        self._pupil_layer.setBounds_(
            Quartz.CGRectMake(0, 0, self._pupil_size, self._pupil_size)
        )
        self._pupil_layer.setPosition_(
            Quartz.CGPointMake(WIDGET_SIZE / 2, WIDGET_SIZE / 2)  # ✅ Quartz, not AppKit
        )
        self._pupil_layer.setCornerRadius_(self._pupil_size / 2)
        self._pupil_layer.setBackgroundColor_(AppKit.NSColor.cyanColor().CGColor())

        orb_layer.addSublayer_(self._pupil_layer)
        self.setContentView_(self._orb_view)

        # --- State ---
        self._transcript_visible = False
        self._transcript_window = TranscriptWindow.alloc().init()

        self._setup_tracking()
        return self

    def _setup_tracking(self):
        AppKit.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            AppKit.NSEventMaskMouseMoved,  # ✅ non-deprecated
            self._mouse_moved
        )

    def _mouse_moved(self, event):
        mouse_loc = AppKit.NSEvent.mouseLocation()
        window_origin = self.frame().origin

        eye_x = window_origin.x + (WIDGET_SIZE / 2)
        eye_y = window_origin.y + (WIDGET_SIZE / 2)

        dx = mouse_loc.x - eye_x
        dy = mouse_loc.y - eye_y
        angle = math.atan2(dy, dx)

        max_dist = 15
        pupil_x = (WIDGET_SIZE / 2) + (max_dist * math.cos(angle))
        pupil_y = (WIDGET_SIZE / 2) + (max_dist * math.sin(angle))

        Quartz.CATransaction.begin()
        Quartz.CATransaction.setDisableActions_(True)
        self._pupil_layer.setPosition_(Quartz.CGPointMake(pupil_x, pupil_y))  # ✅
        Quartz.CATransaction.commit()

        return event

    def mouseUp_(self, event):
        self._transcript_visible = not self._transcript_visible
        if self._transcript_visible:
            frame = self.frame()
            origin = AppKit.NSPoint(
                frame.origin.x + WIDGET_SIZE + 10,
                frame.origin.y
            )
            self._transcript_window.setFrameOrigin_(origin)
            self._transcript_window.makeKeyAndOrderFront_(None)
        else:
            self._transcript_window.orderOut_(None)


def create_advanced_overlay():
    app = AppKit.NSApplication.sharedApplication()
    app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)  # ✅ no Dock icon
    widget = JarvisWidget.alloc().init()
    widget.makeKeyAndOrderFront_(None)
    return widget, app


if __name__ == "__main__":
    widget, app = create_advanced_overlay()
    print("Overlay running. Move mouse to track eyes. Click orb to toggle transcript.")
    app.run()
