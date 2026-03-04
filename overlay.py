import AppKit
import Quartz
import objc
import math

# --- CONFIGURATION ---
ORB_SIZE = 90
DOCK_MARGIN = 20
BUBBLE_WIDTH = 280


class JarvisOrbView(AppKit.NSView):

    def initWithFrame_(self, frame):
        self = objc.super(JarvisOrbView, self).initWithFrame_(frame)
        if self:
            self.setWantsLayer_(True)
            self.layer().setCornerRadius_(ORB_SIZE / 2)
            self.layer().setMasksToBounds_(False)

            # 1. OUTER GLOW LAYER (soft, circular — not square)
            self.glow_layer = Quartz.CALayer.layer()
            glow_size = ORB_SIZE + 40
            self.glow_layer.setFrame_(
                AppKit.NSMakeRect(-20, -20, glow_size, glow_size)
            )
            self.glow_layer.setCornerRadius_(glow_size / 2)
            self.glow_layer.setBackgroundColor_(
                AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0, 0.0, 0.6, 0.0).CGColor()
            )
            # Circular glow using shadow on a rounded layer
            self.glow_layer.setShadowColor_(
                AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0, 0.0, 0.5, 1.0).CGColor()
            )
            self.glow_layer.setShadowRadius_(22)
            self.glow_layer.setShadowOpacity_(0.75)
            self.glow_layer.setShadowOffset_(AppKit.NSMakeSize(0, 0))
            self.layer().addSublayer_(self.glow_layer)

            # 2. GRADIENT BODY
            self.gradient_layer = Quartz.CAGradientLayer.layer()
            self.gradient_layer.setFrame_(self.bounds())
            self.gradient_layer.setCornerRadius_(ORB_SIZE / 2)
            self.gradient_layer.setMasksToBounds_(True)

            # Diagonal gradient: hot pink → violet → deep purple
            hot_pink   = AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0,  0.15, 0.55, 1.0).CGColor()
            violet     = AppKit.NSColor.colorWithRed_green_blue_alpha_(0.75, 0.0,  0.9,  1.0).CGColor()
            deep_purple= AppKit.NSColor.colorWithRed_green_blue_alpha_(0.35, 0.0,  0.75, 1.0).CGColor()
            self.gradient_layer.setColors_([hot_pink, violet, deep_purple])
            self.gradient_layer.setStartPoint_(AppKit.NSMakePoint(0.0, 1.0))  # top-left
            self.gradient_layer.setEndPoint_(AppKit.NSMakePoint(1.0, 0.0))    # bottom-right
            self.layer().addSublayer_(self.gradient_layer)

            # 3. INNER SPECULAR SHINE (top highlight to fake 3D depth)
            self.shine_layer = Quartz.CAGradientLayer.layer()
            shine_h = ORB_SIZE * 0.45
            self.shine_layer.setFrame_(AppKit.NSMakeRect(ORB_SIZE * 0.1, ORB_SIZE * 0.52, ORB_SIZE * 0.8, shine_h))
            self.shine_layer.setCornerRadius_(shine_h / 2)
            self.shine_layer.setMasksToBounds_(True)
            white_bright = AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0, 1.0, 1.0, 0.35).CGColor()
            white_clear  = AppKit.NSColor.colorWithRed_green_blue_alpha_(1.0, 1.0, 1.0, 0.0).CGColor()
            self.shine_layer.setColors_([white_bright, white_clear])
            self.shine_layer.setStartPoint_(AppKit.NSMakePoint(0.5, 1.0))
            self.shine_layer.setEndPoint_(AppKit.NSMakePoint(0.5, 0.0))
            self.layer().addSublayer_(self.shine_layer)

            # 4. EYES (white pills)
            self.left_eye  = self._create_eye()
            self.right_eye = self._create_eye()
            self.left_eye.setPosition_(AppKit.NSMakePoint(ORB_SIZE * 0.35, ORB_SIZE * 0.50))
            self.right_eye.setPosition_(AppKit.NSMakePoint(ORB_SIZE * 0.65, ORB_SIZE * 0.50))
            self.layer().addSublayer_(self.left_eye)
            self.layer().addSublayer_(self.right_eye)

            self.controller = None
            self.tracking_area = None

            # Global monitor: tracks cursor anywhere on screen
            self._global_monitor = AppKit.NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(
                AppKit.NSEventMaskMouseMoved,
                self._on_global_mouse_move
            )
            # Local monitor: covers cursor inside this app's own window
            self._local_monitor = AppKit.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
                AppKit.NSEventMaskMouseMoved,
                lambda e: (self._on_global_mouse_move(e), e)[1]
            )

        return self

    def _create_eye(self):
        eye = Quartz.CALayer.layer()
        eye.setBounds_(AppKit.NSMakeRect(0, 0, 16, 24))
        eye.setBackgroundColor_(AppKit.NSColor.whiteColor().CGColor())
        eye.setCornerRadius_(8)
        # Subtle shadow on eyes for depth
        eye.setShadowColor_(AppKit.NSColor.blackColor().CGColor())
        eye.setShadowRadius_(3)
        eye.setShadowOpacity_(0.3)
        eye.setShadowOffset_(AppKit.NSMakeSize(0, -1))
        return eye

    def _on_global_mouse_move(self, event):
        screen_pt = AppKit.NSEvent.mouseLocation()
        win_frame = self.window().frame()
        win_pt = AppKit.NSMakePoint(
            screen_pt.x - win_frame.origin.x,
            screen_pt.y - win_frame.origin.y
        )
        view_pt = self.convertPoint_fromView_(win_pt, None)
        self._move_pupil(self.left_eye, view_pt)
        self._move_pupil(self.right_eye, view_pt)

    def _move_pupil(self, eye_layer, target_pt):
        eye_center = eye_layer.position()
        dx = target_pt.x - eye_center.x
        dy = target_pt.y - eye_center.y
        angle = math.atan2(dy, dx)

        max_dist = 4.5
        move_x = max_dist * math.cos(angle)
        move_y = max_dist * math.sin(angle)

        Quartz.CATransaction.begin()
        Quartz.CATransaction.setAnimationDuration_(0.12)
        t = Quartz.CATransform3DMakeTranslation(move_x, move_y, 0)
        eye_layer.setTransform_(t)
        Quartz.CATransaction.commit()

    def dealloc(self):
        if self._global_monitor:
            AppKit.NSEvent.removeMonitor_(self._global_monitor)
        if self._local_monitor:
            AppKit.NSEvent.removeMonitor_(self._local_monitor)
        objc.super(JarvisOrbView, self).dealloc()

    def updateTrackingAreas(self):
        pass

    def mouseDown_(self, event):
        self.window().performWindowDragWithEvent_(event)

    def mouseUp_(self, event):
        if event.clickCount() == 2 and self.controller:
            self.controller.toggle_dock()


class ChatBubble(AppKit.NSWindow):

    def init_with_text(self, text, parent_frame):
        width = BUBBLE_WIDTH
        height = 80

        x = parent_frame.origin.x + (ORB_SIZE - width) / 2
        y = parent_frame.origin.y + ORB_SIZE + 10

        rect = AppKit.NSMakeRect(x, y, width, height)
        style = AppKit.NSWindowStyleMaskBorderless

        self = objc.super(ChatBubble, self).initWithContentRect_styleMask_backing_defer_(
            rect, style, 2, False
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
        lbl.setWraps_(True)
        lbl.setFont_(AppKit.NSFont.systemFontOfSize_(14))

        self.contentView().addSubview_(lbl)
        return self


class JarvisController(AppKit.NSObject):

    def init(self):
        self = objc.super(JarvisController, self).init()
        self.chat_window = None
        self.is_collapsed = False

        rect = AppKit.NSMakeRect(100, 100, ORB_SIZE, ORB_SIZE)
        self.window = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            rect, AppKit.NSWindowStyleMaskBorderless, 2, False
        )
        self.window.setLevel_(AppKit.NSFloatingWindowLevel)
        self.window.setBackgroundColor_(AppKit.NSColor.clearColor())
        self.window.setOpaque_(False)
        self.window.setMovable_(False)
        self.window.setHasShadow_(False)  # No default window shadow box

        self.orb_view = JarvisOrbView.alloc().initWithFrame_(rect)
        self.orb_view.controller = self
        self.window.setContentView_(self.orb_view)

        return self

    def show(self):
        self.window.makeKeyAndOrderFront_(None)

    def toggle_chat(self, text="Listening..."):
        if self.chat_window:
            self.chat_window.close()
            self.chat_window = None
        else:
            self.chat_window = ChatBubble.alloc().init_with_text(text, self.window.frame())
            self.chat_window.makeKeyAndOrderFront_(None)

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
    print("Pink Orb Online.")
    print("  - Drag to move")
    print("  - Double-click to dock/undock to bottom-left")
    app.run()
