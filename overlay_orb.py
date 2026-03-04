import AppKit
import Quartz
import objc
import math

ORB_SIZE = 90
DOCK_MARGIN = 20
BUBBLE_WIDTH = 280


class JarvisOrbView(AppKit.NSView):
    def initWithFrame_(self, frame):
        self = objc.super(JarvisOrbView, self).initWithFrame_(frame)
        if self is None:
            return None

        self.setWantsLayer_(True)
        self.layer().setCornerRadius_(ORB_SIZE / 2)
        self.layer().setMasksToBounds_(False)

        # ✅ Don't set gradient frame here — do it in layout
        self._gradient_layer = Quartz.CAGradientLayer.layer()
        self._gradient_layer.setCornerRadius_(ORB_SIZE / 2)

        pink   = AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0, 0.0, 0.5, 1.0).CGColor()
        purple = AppKit.NSColor.colorWithRed_green_blue_alpha_(0.5, 0.0, 1.0, 1.0).CGColor()
        self._gradient_layer.setColors_([pink, purple])
        self._gradient_layer.setShadowColor_(pink)
        self._gradient_layer.setShadowRadius_(15)
        self._gradient_layer.setShadowOpacity_(0.8)
        self._gradient_layer.setShadowOffset_(Quartz.CGSizeMake(0, 0))

        self.layer().addSublayer_(self._gradient_layer)

        self._left_eye  = self._create_eye()
        self._right_eye = self._create_eye()
        self._left_eye.setPosition_(Quartz.CGPointMake(ORB_SIZE * 0.35, ORB_SIZE * 0.55))
        self._right_eye.setPosition_(Quartz.CGPointMake(ORB_SIZE * 0.65, ORB_SIZE * 0.55))
        self.layer().addSublayer_(self._left_eye)
        self.layer().addSublayer_(self._right_eye)

        self._tracking_area = None
        self._controller = None
        return self

    # ✅ Set gradient frame here — AFTER layout, bounds are correct
    def layout(self):
        objc.super(JarvisOrbView, self).layout()
        self._gradient_layer.setFrame_(self.bounds())

    def _create_eye(self):
        eye = Quartz.CALayer.layer()
        eye.setBounds_(Quartz.CGRectMake(0, 0, 18, 26))
        eye.setBackgroundColor_(AppKit.NSColor.whiteColor().CGColor())
        eye.setCornerRadius_(9)
        return eye

    def updateTrackingAreas(self):
        if self._tracking_area:
            self.removeTrackingArea_(self._tracking_area)
        options = (
            AppKit.NSTrackingAreaOptions.NSTrackingMouseEnteredAndExited |
            AppKit.NSTrackingAreaOptions.NSTrackingMouseMoved |
            AppKit.NSTrackingAreaOptions.NSTrackingActiveAlways
        )
        self._tracking_area = AppKit.NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            self.bounds(), options, self, None
        )
        self.addTrackingArea_(self._tracking_area)

    def mouseMoved_(self, event):
        mouse_loc = self.window().mouseLocationOutsideOfEventStream()
        pt = self.convertPoint_fromView_(mouse_loc, None)
        self._move_eye(self._left_eye, pt)
        self._move_eye(self._right_eye, pt)

    def _move_eye(self, eye_layer, target_pt):
        eye_center = eye_layer.position()
        dx = target_pt.x - eye_center.x
        dy = target_pt.y - eye_center.y
        angle = math.atan2(dy, dx)
        max_dist = 4.0
        Quartz.CATransaction.begin()
        Quartz.CATransaction.setAnimationDuration_(0.1)
        t = Quartz.CATransform3DMakeTranslation(
            max_dist * math.cos(angle),
            max_dist * math.sin(angle), 0
        )
        eye_layer.setTransform_(t)
        Quartz.CATransaction.commit()

    def mouseDown_(self, event):
        if self._controller:
            self._controller.start_drag(event)


# ✅ Override canBecomeKeyWindow so borderless window can receive focus
class JarvisWindow(AppKit.NSWindow):
    def canBecomeKeyWindow(self):
        return True

    def canBecomeMainWindow(self):
        return True


class ChatBubble(AppKit.NSWindow):
    def canBecomeKeyWindow(self):
        return True


def make_chat_bubble(text, parent_frame):
    width, height = BUBBLE_WIDTH, 80
    x = parent_frame.origin.x + (ORB_SIZE - width) / 2
    y = parent_frame.origin.y + ORB_SIZE + 10

    bubble = ChatBubble.alloc().initWithContentRect_styleMask_backing_defer_(
        AppKit.NSMakeRect(x, y, width, height),
        AppKit.NSWindowStyleMaskBorderless, 2, False
    )
    if bubble is None:
        return None

    bubble.setBackgroundColor_(AppKit.NSColor.blackColor().colorWithAlphaComponent_(0.8))
    bubble.setOpaque_(False)
    bubble.setLevel_(AppKit.NSFloatingWindowLevel)
    bubble.contentView().setWantsLayer_(True)
    bubble.contentView().layer().setCornerRadius_(16)
    bubble.contentView().layer().setMasksToBounds_(True)

    lbl = AppKit.NSTextField.alloc().initWithFrame_(
        AppKit.NSMakeRect(15, 10, width - 30, height - 20)
    )
    lbl.setStringValue_(text)
    lbl.setTextColor_(AppKit.NSColor.whiteColor())
    lbl.setBezeled_(False)
    lbl.setDrawsBackground_(False)
    lbl.setEditable_(False)
    lbl.setFont_(AppKit.NSFont.systemFontOfSize_(14))

    container = AppKit.NSView.alloc().initWithFrame_(
        AppKit.NSMakeRect(0, 0, width, height)
    )
    container.addSubview_(lbl)
    bubble.setContentView_(container)
    return bubble


class JarvisController(AppKit.NSObject):
    def init(self):
        self = objc.super(JarvisController, self).init()
        if self is None:
            return None

        self._chat_window  = None
        self._is_collapsed = False

        # ✅ View frame must be (0,0,w,h) — local coords, not screen coords
        view_rect   = AppKit.NSMakeRect(0, 0, ORB_SIZE, ORB_SIZE)
        # ✅ Window placed on screen at (300, 400) — center-ish
        window_rect = AppKit.NSMakeRect(300, 400, ORB_SIZE, ORB_SIZE)

        self._window = JarvisWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            window_rect, AppKit.NSWindowStyleMaskBorderless, 2, False
        )
        self._window.setLevel_(AppKit.NSFloatingWindowLevel)
        self._window.setBackgroundColor_(AppKit.NSColor.clearColor())
        self._window.setOpaque_(False)
        self._window.setMovable_(False)
        self._window.setHasShadow_(False)

        self._orb_view = JarvisOrbView.alloc().initWithFrame_(view_rect)
        self._orb_view._controller = self
        self._window.setContentView_(self._orb_view)
        return self

    def show(self):
        self._window.orderFrontRegardless()  # ✅ Forces window to front, no focus needed

    def start_drag(self, event):
        self._window.performWindowDragWithEvent_(event)

    def toggle_chat(self, text="Listening..."):
        if self._chat_window:
            self._chat_window.close()
            self._chat_window = None
        else:
            self._chat_window = make_chat_bubble(text, self._window.frame())
            if self._chat_window:
                self._chat_window.orderFrontRegardless()

    def mouseUp_(self, event):
        if event.clickCount() == 2:
            self.toggle_dock()

    def toggle_dock(self):
        screen = self._window.screen().frame()
        if not self._is_collapsed:
            self._window.setFrameOrigin_(AppKit.NSPoint(DOCK_MARGIN, DOCK_MARGIN))
            self._is_collapsed = True
        else:
            self._window.setFrameOrigin_(AppKit.NSPoint(
                screen.size.width / 2, screen.size.height / 2
            ))
            self._is_collapsed = False


if __name__ == "__main__":
    app = AppKit.NSApplication.sharedApplication()
    # ✅ Accessory policy: no Dock icon, but window still shows
    app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)

    controller = JarvisController.alloc().init()
    controller.show()

    print("Pink Orb online. Drag it. Eyes follow cursor. Double-click to dock.")
    app.run()
