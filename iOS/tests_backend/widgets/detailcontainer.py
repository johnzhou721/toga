from toga_iOS.container import TogaContainerView
from toga_iOS.libs import NSIndexPath, UITableViewCellAccessoryDisclosureIndicator

from .base import SimpleProbe


class DetailContainerProbe(SimpleProbe):
    native_class = TogaContainerView

    def __init__(self, widget):
        super().__init__(widget)
        self.scaffold_impl = widget.scaffold._impl
        self.nav_controller = self.scaffold_impl.nav_controller

    @property
    def navigation_bar_hidden(self):
        return bool(self.nav_controller.isNavigationBarHidden())

    def set_navigation_bar_hidden(self, hidden):
        # Simulate a plain Window, which hides the navigation bar.
        self.scaffold_impl.navigation_bar_hidden = hidden

    @property
    def detail_title(self):
        return str(self.nav_controller.navigationBar.topItem.title)

    def assert_detail_shown(self, detail):
        container = self.scaffold_impl.current_container
        assert self.nav_controller.topViewController == container.controller
        assert container.content is detail._impl

    def assert_detail_hidden(self):
        # No screen is left pushed on top of the root content.
        assert not self.scaffold_impl.pushed_containers
        assert len(self.nav_controller.viewControllers) == 1

    def go_back(self):
        # Equivalent to the user pressing the back button.
        self.scaffold_impl.pop()

    async def wait_for_navigation(self, message):
        # Wait until a push or pop animation has completed, and the Scaffold has
        # caught up with the navigation stack.
        def navigation_complete():
            assert self.nav_controller.transitionCoordinator() is None
            assert self.nav_controller.topViewController.view.window is not None
            assert len(self.scaffold_impl.pushed_containers) == (
                len(self.nav_controller.viewControllers) - 1
            )

        await self._wait_for_assertion(navigation_complete)
        await self.redraw(message)

    def has_detail_indicator(self, context):
        owner = self.impl.container.nearest_controlled_container
        assert self.impl.context_container.nearest_controlled_container is owner
        parent = context._impl.native_controller.parentViewController
        if self.impl.context_container.content is context._impl:
            assert parent == owner.controller
        else:
            assert parent is None

        # Need to use the long form of this method because the first argument when used
        # as a selector is ambiguous with a property of the same name on the object.
        cell = context._impl.native.delegate.tableView_cellForRowAtIndexPath_(
            context._impl.native,
            NSIndexPath.indexPathForRow(0, inSection=0),
        )
        return cell.accessoryType == UITableViewCellAccessoryDisclosureIndicator

    async def check_horizontal_insets(self, strip):
        page = self.scaffold_impl.current_container
        window = self.widget.window._impl.native
        view = strip._impl.native
        original = page.controller.additionalSafeAreaInsets

        def sides(insets):
            return insets.left, insets.right

        def check(extra_left, extra_right):
            # A vertical parent may already place its document inside the safe
            # area. Only the part overlapping the strip needs adjustment.
            frame = view.convertRect_toView_(view.bounds, page.native)
            width = page.native.bounds.size.width
            safe = window.safeAreaInsets
            left = max(0, safe.left + extra_left - frame.origin.x)
            right = max(
                0,
                safe.right + extra_right - (width - frame.origin.x - frame.size.width),
            )
            adjusted = view.adjustedContentInset
            parent = strip._impl.container
            if page.content is not strip._impl:
                outer = page.content.native
                print(
                    f"Vertical parent safe={sides(outer.safeAreaInsets)} "
                    f"adjusted={sides(outer.adjustedContentInset)} "
                    f"document={parent.native.frame}"
                )
            print(
                f"Horizontal detail: window={sides(safe)} "
                f"navigation={sides(self.nav_controller.view.safeAreaInsets)} "
                f"page={sides(page.native.safeAreaInsets)} "
                f"parent={sides(parent.native.safeAreaInsets)} "
                f"strip={sides(view.safeAreaInsets)} frame={frame} "
                f"raw={sides(view.contentInset)} adjusted={sides(adjusted)} "
                f"offset={view.contentOffset.x} content={view.contentSize.width} "
                f"document={strip._impl.document_container.width}"
            )
            assert view.contentSize.width > frame.size.width
            assert sides(page.native.safeAreaInsets) == (
                safe.left + extra_left,
                safe.right + extra_right,
            )
            assert sides(view.safeAreaInsets) == (left, right)
            assert sides(adjusted) == (left, right)
            assert view.contentOffset.x == -left
            assert strip.max_horizontal_position == int(
                view.contentSize.width - frame.size.width + left + right
            )

        await self.redraw("Checking actual device insets", delay=0.1)
        check(original.left, original.right)
        # Also exercise both edges on portrait simulators with no cutout.
        extra = page.controller.additionalSafeAreaInsets
        extra.left += 31
        extra.right += 17
        try:
            page.controller.additionalSafeAreaInsets = extra
            await self.redraw("Checking asymmetric page insets", delay=0.1)
            check(extra.left, extra.right)
        finally:
            page.controller.additionalSafeAreaInsets = original
