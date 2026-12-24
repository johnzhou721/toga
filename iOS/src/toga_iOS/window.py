from rubicon.objc import (
    Block,
    NSInteger,
    NSPoint,
    NSRect,
    NSSize,
    ObjCBlock,
    ObjCInstance,
    objc_id,
    objc_method,
    objc_property,
)

import toga
from toga.constants import WindowState
from toga.types import Position, Size
from toga_iOS.images import nsdata_to_bytes
from toga_iOS.libs import (
    NSData,
    UIColor,
    UIGraphicsImageRenderer,
    UIImage,
    UIResponder,
    UIScreen,
    UIWindow,
    UIWindowScene,
    UIWindowSceneDelegate,
    core_graphics,
    uikit,
)

from .screens import Screen as ScreenImpl


def _window_impl(scene):
    """The Toga window implementation displayed by `scene`, or None.

    A scene is bound to a window when it connects; iOS may send some scene
    events (such as geometry updates) before that happens.
    """
    for window in toga.App.app.windows:  # pragma: no branch
        native_scene = window._impl.native.windowScene
        if native_scene is not None and native_scene.ptr.value == scene.ptr.value:
            return window._impl
    return None  # pragma: no cover


class PythonSceneDelegate(UIResponder, protocols=(UIWindowSceneDelegate,)):
    # UIWindowSceneDelegate requires a 'window' property
    window = objc_property()

    @objc_method
    def scene_willConnectToSession_options_(self, scene, session, options) -> None:
        # iOS apps currently have a single window, created before the scene
        # connects; bind this scene (and its delegate) to that window.
        toga.App.app.current_window._impl.uikit_scene_willConnectToSession_options(
            self, scene, session, options
        )

    @objc_method
    def sceneDidDisconnect_(self, scene) -> None:  # pragma: no cover
        impl = _window_impl(scene)
        if impl is not None:
            impl.uikit_sceneDidDisconnect(scene)

    @objc_method
    def scene_openURLContexts_(self, scene, URLContexts) -> None:  # pragma: no cover
        impl = _window_impl(scene)
        if impl is not None:
            impl.uikit_scene_openURLContexts(scene, URLContexts)

    @objc_method
    def sceneDidBecomeActive_(self, scene) -> None:
        impl = _window_impl(scene)
        if impl is not None:  # pragma: no branch
            impl.uikit_sceneDidBecomeActive(scene)

    @objc_method
    def sceneWillResignActive_(self, scene) -> None:
        impl = _window_impl(scene)
        if impl is not None:  # pragma: no branch
            impl.uikit_sceneWillResignActive(scene)

    @objc_method
    def sceneDidEnterBackground_(self, scene) -> None:
        impl = _window_impl(scene)
        if impl is not None:  # pragma: no branch
            impl.uikit_sceneDidEnterBackground(scene)

    @objc_method
    def sceneWillEnterForeground_(self, scene) -> None:
        impl = _window_impl(scene)
        if impl is not None:  # pragma: no branch
            impl.uikit_sceneWillEnterForeground(scene)

    @objc_method
    def stateRestorationActivityForScene_(
        self, scene
    ) -> ObjCInstance:  # pragma: no cover
        impl = _window_impl(scene)
        if impl is not None:
            return impl.uikit_stateRestorationActivityForScene(scene)

    @objc_method
    def scene_restoreInteractionStateWithUserActivity_(
        self, scene, stateRestorationActivity
    ) -> None:  # pragma: no cover
        impl = _window_impl(scene)
        if impl is not None:
            impl.uikit_scene_restoreInteractionStateWithUserActivity(
                scene, stateRestorationActivity
            )

    @objc_method
    def scene_willContinueUserActivityWithType_(
        self, scene, userActivityType
    ) -> None:  # pragma: no cover
        impl = _window_impl(scene)
        if impl is not None:
            impl.uikit_scene_willContinueUserActivityWithType(
                scene, str(userActivityType)
            )

    @objc_method
    def scene_continueUserActivity_(
        self, scene, userActivity
    ) -> None:  # pragma: no cover
        impl = _window_impl(scene)
        if impl is not None:
            impl.uikit_scene_continueUserActivity(scene, userActivity)

    @objc_method
    def scene_didFailToContinueUserActivityWithType_error_(
        self, scene, userActivityType, error
    ) -> None:  # pragma: no cover
        impl = _window_impl(scene)
        if impl is not None:
            impl.uikit_scene_didFailToContinueUserActivityWithType_error(
                scene, str(userActivityType), error
            )

    @objc_method
    def scene_didUpdateUserActivity_(
        self, scene, userActivity
    ) -> None:  # pragma: no cover
        impl = _window_impl(scene)
        if impl is not None:
            impl.uikit_scene_didUpdateUserActivity(scene, userActivity)

    @objc_method
    def windowScene_didUpdateCoordinateSpace_interfaceOrientation_traitCollection_(
        self,
        windowScene,
        previousCoordinateSpace,
        previousInterfaceOrientation: NSInteger,
        previousTraitCollection,
    ) -> None:  # pragma: no cover
        impl = _window_impl(windowScene)
        if impl is not None:
            impl.uikit_windowScene_didUpdateCoordinateSpace_interfaceOrientation_traitCollection(
                windowScene,
                previousCoordinateSpace,
                previousInterfaceOrientation,
                previousTraitCollection,
            )

    @objc_method
    def windowScene_didUpdateEffectiveGeometry_(
        self, windowScene, previousEffectiveGeometry
    ) -> None:  # pragma: no cover
        impl = _window_impl(windowScene)
        if impl is not None:
            impl.uikit_windowScene_didUpdateEffectiveGeometry(
                windowScene, previousEffectiveGeometry
            )

    @objc_method
    def windowScene_performActionForShortcutItem_completionHandler_(
        self, windowScene, shortcutItem, completionHandler
    ) -> None:  # pragma: no cover
        impl = _window_impl(windowScene)
        if impl is not None:
            impl.uikit_windowScene_performActionForShortcutItem_completionHandler(
                windowScene,
                shortcutItem,
                ObjCBlock(completionHandler, None, bool),
            )
        else:
            ObjCBlock(completionHandler, None, bool)(False)

    @objc_method
    def windowScene_userDidAcceptCloudKitShareWithMetadata_(
        self, windowScene, cloudKitShareMetadata
    ) -> None:  # pragma: no cover
        impl = _window_impl(windowScene)
        if impl is not None:
            impl.uikit_windowScene_userDidAcceptCloudKitShareWithMetadata(
                windowScene, cloudKitShareMetadata
            )


class Window:
    def __init__(self, interface, position, size):
        self.interface = interface
        self.interface._impl = self

        self.native = UIWindow.alloc().initWithFrame(UIScreen.mainScreen.bounds)
        # Keep the active scaffold until the scene connects. Moving a controller
        # out of a visible startup window unbalances UIKit appearance transitions.
        self.scaffold = self.interface._scaffold._impl

        # Set the background color of the root content.
        try:
            # systemBackgroundColor() was introduced in iOS 13
            # We don't test on iOS 12, so mark the other branch as nocover
            self.native.backgroundColor = UIColor.systemBackgroundColor()
        except AttributeError:  # pragma: no cover
            self.native.backgroundColor = UIColor.whiteColor

        self._navigation_bar_hidden = True

    ######################################################################
    # Window properties
    ######################################################################

    def get_title(self):
        return str(self.scaffold.title)

    def set_title(self, title):
        self.scaffold.title = title

    ######################################################################
    # Platform-specific scene lifecycle hooks
    #
    # Each window is displayed by a UIWindowScene; that scene's delegate
    # forwards each UIWindowSceneDelegate method to the hooks below.
    ######################################################################

    def uikit_scene_willConnectToSession_options(
        self, delegate, scene, session, options
    ):
        """Invoked by `scene:willConnectToSession:options:`.

        By default, this replaces the window's native `UIWindow` with one made
        for the scene, assigns it to the scene delegate's `window` property, and
        makes it key and visible. An override must call the base implementation.

        Unlike the other scene hooks, this also receives the `UIWindowSceneDelegate`
        instance as `delegate`, because the window must be assigned to it.
        """
        assert isinstance(scene, UIWindowScene), "iOS should provide UIWindowScene"

        # The window is created before UIKit connects a scene. A UIWindow
        # created with initWithFrame: and attached to a scene afterwards keeps
        # its portrait safe area insets after the device rotates; one created
        # with initWithWindowScene: follows the scene. Replace the startup
        # window with one created for the scene, holding the window's content.
        window = UIWindow.alloc().initWithWindowScene(scene)
        window.backgroundColor = self.native.backgroundColor
        self.native = window
        window.rootViewController = self.scaffold.nav_controller

        delegate.window = window
        window.makeKeyAndVisible()

    def uikit_sceneDidDisconnect(self, scene):
        """Invoked by `sceneDidDisconnect:`. No-op by default."""

    def uikit_scene_openURLContexts(self, scene, URLContexts):
        """Invoked by `scene:openURLContexts:`. No-op by default.

        iOS calls this when the app is asked to open one or more URLs (for
        example, a document sent from Files) while the scene is already
        connected. `URLContexts` is an `NSSet` of `UIOpenURLContext`. URLs that
        launch the app are instead in the `URLContexts` of the connection
        options passed to `uikit_scene_willConnectToSession_options()`.
        """

    def uikit_sceneDidBecomeActive(self, scene):
        """Invoked by `sceneDidBecomeActive:`.

        By default, this tells the window it has gained focus. An override
        must call the base implementation.
        """
        self.interface.on_gain_focus()

    def uikit_sceneWillResignActive(self, scene):
        """Invoked by `sceneWillResignActive:`.

        By default, this tells the window it has lost focus. An override must
        call the base implementation.
        """
        self.interface.on_lose_focus()

    def uikit_sceneDidEnterBackground(self, scene):
        """Invoked by `sceneDidEnterBackground:`.

        By default, this tells the window it has been hidden. An override must
        call the base implementation.
        """
        self.interface.on_hide()

    def uikit_sceneWillEnterForeground(self, scene):
        """Invoked by `sceneWillEnterForeground:`.

        By default, this tells the window it is being shown. An override must
        call the base implementation.
        """
        self.interface.on_show()

    def uikit_stateRestorationActivityForScene(self, scene):
        """Invoked by `stateRestorationActivityForScene:`.

        Returns `None` (nothing to restore) by default.
        """

    def uikit_scene_restoreInteractionStateWithUserActivity(
        self, scene, stateRestorationActivity
    ):
        """Invoked by `scene:restoreInteractionStateWithUserActivity:`. No-op by
        default."""

    def uikit_scene_willContinueUserActivityWithType(self, scene, userActivityType):
        """Invoked by `scene:willContinueUserActivityWithType:`. No-op by default.

        `userActivityType` is a `str`.
        """

    def uikit_scene_continueUserActivity(self, scene, userActivity):
        """Invoked by `scene:continueUserActivity:`. No-op by default."""

    def uikit_scene_didFailToContinueUserActivityWithType_error(
        self, scene, userActivityType, error
    ):
        """Invoked by `scene:didFailToContinueUserActivityWithType:error:`. No-op by
        default.

        `userActivityType` is a `str`.
        """

    def uikit_scene_didUpdateUserActivity(self, scene, userActivity):
        """Invoked by `scene:didUpdateUserActivity:`. No-op by default."""

    def uikit_windowScene_didUpdateCoordinateSpace_interfaceOrientation_traitCollection(
        self,
        windowScene,
        previousCoordinateSpace,
        previousInterfaceOrientation,
        previousTraitCollection,
    ):
        """Invoked by
        `windowScene:didUpdateCoordinateSpace:interfaceOrientation:traitCollection:`,
        when the scene's size, orientation or traits change. No-op by default.

        The arguments are the *previous* values; read the new ones from
        `windowScene`. `previousInterfaceOrientation` is an `int`
        (`UIInterfaceOrientation`).
        """

    def uikit_windowScene_didUpdateEffectiveGeometry(
        self, windowScene, previousEffectiveGeometry
    ):
        """Invoked by `windowScene:didUpdateEffectiveGeometry:` (iOS 26 and later).
        No-op by default."""

    def uikit_windowScene_performActionForShortcutItem_completionHandler(
        self, windowScene, shortcutItem, completionHandler
    ):
        """Invoked by `windowScene:performActionForShortcutItem:completionHandler:`,
        when the user picks a Home Screen quick action.

        `completionHandler` is a callable that must be called exactly once, with a
        `bool` saying whether the action was handled. By default, it is called
        with `False`.
        """
        completionHandler(False)  # pragma: no cover

    def uikit_windowScene_userDidAcceptCloudKitShareWithMetadata(
        self, windowScene, cloudKitShareMetadata
    ):
        """Invoked by `windowScene:userDidAcceptCloudKitShareWithMetadata:`. No-op by
        default."""

    ######################################################################
    # Window lifecycle
    ######################################################################

    def close(self):  # pragma: no cover
        # An iOS app only ever contains a main window, and that window *can't* be
        # closed, so the platform-specific close handling is never triggered.
        pass

    def set_app(self, app):
        if len(app.interface.windows) > 1:
            raise RuntimeError("Secondary windows cannot be created on iOS")

    def show(self):
        self.native.makeKeyAndVisible()

    ######################################################################
    # Window content and resources
    ######################################################################

    def set_scaffold(self, scaffold):
        # Screens pushed on the old scaffold's content go away with it.
        self.scaffold.pop_to_root()
        # Get the current title and sync it up with the new scaffold.
        scaffold.title = self.get_title()
        self.scaffold = scaffold
        if self.native.rootViewController is not None:
            self.native.rootViewController = self.scaffold.nav_controller
        self.scaffold.navigation_bar_hidden = self._navigation_bar_hidden

    ######################################################################
    # Window size
    ######################################################################

    def get_size(self) -> Size:
        return Size(
            int(UIScreen.mainScreen.bounds.size.width),
            int(UIScreen.mainScreen.bounds.size.height),
        )

    def set_size(self, size):
        # Does nothing on mobile
        pass

    ######################################################################
    # Window position
    ######################################################################

    def get_current_screen(self):
        return ScreenImpl(UIScreen.mainScreen)

    def get_position(self) -> Position:
        return Position(0, 0)

    def set_position(self, position):
        # Does nothing on mobile
        pass

    ######################################################################
    # Window visibility
    ######################################################################

    def get_visible(self):
        # The window is hidden as default by the system, unless makeKeyAndVisible
        # has been called on the UIWindow. Requesting the same visibility as the
        # current visibility state is a no-op and is ignored at the core level.
        # So, always check if the window is currently hidden or not, to ensure that
        # the other APIs that are dependent on get_visible() work correctly.
        return not bool(self.native.isHidden())

    def hide(self):
        # A no-op, as the window cannot be hidden.
        pass

    ######################################################################
    # Window state
    ######################################################################

    def get_window_state(self, in_progress_state=False):
        # Windows are always in NORMAL state.
        return WindowState.NORMAL

    def set_window_state(self, state):
        # Window state setting is not implemented on iOS.
        pass

    ######################################################################
    # Window capabilities
    ######################################################################

    def get_image_data(self):
        # This is... baroque.
        #
        # The iOS root container has an offset at the top, because the root view
        # flows *under* the title bar. We don't want this in the screenshot.
        #
        # You can render a view using UIView.drawViewHierarchyInRect(), which
        # takes a rect defining the region to be captured. It needs to be
        # invoked in a graphics rendering context, which is initialized with a
        # size. You'd *think* that you could specify the size of the final
        # output image, and then render a rectangle that has that size at any
        # position offset you choose... but no. If you do this, you end up with
        # the *full* view, scaled to fit the provided size of the graphics
        # context, with the offset being used in reverse to offset the origin of
        # the scaling function. I'm sure this is useful to someone, but it's not
        # useful to us.
        #
        # So - we capture the *entire* view, then crop to remove the section at
        # the top of the image.
        #
        # Of course, the screenshot functionality uses UIImage, and UIImage has
        # tooling to convert into PNG format... but doesn't contain *crop*
        # functionality.
        #
        # So, we need to convert from UIImage to CGImage, and use Core Graphics
        # to crop the image.
        #
        # Except that UIImage works in scaled coordinate, and Core Graphics
        # works in native coordinates, so we need to do a size transformation
        # along the way.
        #
        # I need a drink.
        container = self.scaffold.current_container

        renderer = UIGraphicsImageRenderer.alloc().initWithSize(
            container.native.bounds.size
        )

        def render(context):
            container.native.drawViewHierarchyInRect(
                container.native.bounds, afterScreenUpdates=True
            )

        # Render the full image
        full_image = UIImage.imageWithData(
            renderer.PNGDataWithActions(Block(render, None, objc_id))
        )

        # Crop to the container's content area (offsetting for the header), in
        # raw coordinates. This includes any margin on the root content widget.
        image_bounds = NSRect(
            NSPoint(
                container.left_inset * UIScreen.mainScreen.scale,
                container.top_inset * UIScreen.mainScreen.scale,
            ),
            NSSize(
                container.width * UIScreen.mainScreen.scale,
                container.height * UIScreen.mainScreen.scale,
            ),
        )

        # Crop the image,
        cropped_image = core_graphics.CGImageCreateWithImageInRect(
            full_image.CGImage, image_bounds
        )
        # Convert back into a UIGraphics
        final_image = UIImage.imageWithCGImage(cropped_image)
        # Convert into PNG data.
        return nsdata_to_bytes(NSData(uikit.UIImagePNGRepresentation(final_image)))


class MainWindow(Window):
    def create_toolbar(self):
        # No toolbar handling at present
        pass

    def __init__(self, interface, position, size):
        super().__init__(interface, position, size)
        self._navigation_bar_hidden = False
