import "../analyticsEventTracker";

describe("<analytics-event-tracker>", () => {
	afterEach(() => {
		delete window._paq;
		document.body.innerHTML = "";
		jest.restoreAllMocks();
	});

	function mount(html) {
		document.body.innerHTML = html;
		return document.querySelector("analytics-event-tracker");
	}

	it("tracks a click bubbling up from a child element", () => {
		window._paq = [];
		const tracker = mount(`
			<analytics-event-tracker category="Navigation" action="menu-click" name="Home">
				<button>Home</button>
			</analytics-event-tracker>
		`);
		tracker.querySelector("button").click();
		expect(window._paq).toEqual([
			["trackEvent", "Navigation", "menu-click", "Home"],
		]);
	});

	it("includes a numeric value when the value attribute is set", () => {
		window._paq = [];
		const tracker = mount(`
			<analytics-event-tracker category="Cat" action="Act" name="Name" value="5">
				<button>Go</button>
			</analytics-event-tracker>
		`);
		tracker.querySelector("button").click();
		expect(window._paq).toEqual([["trackEvent", "Cat", "Act", "Name", 5]]);
	});

	it("falls back to defaults for category, action, and name", () => {
		window._paq = [];
		const tracker = mount(`
			<analytics-event-tracker>
				<button>Go</button>
			</analytics-event-tracker>
		`);
		tracker.querySelector("button").click();
		expect(window._paq).toEqual([["trackEvent", "General", "click", "button"]]);
	});

	it("ignores events targeting the element itself", () => {
		window._paq = [];
		const tracker = mount(`
			<analytics-event-tracker category="Cat" action="Act">
				<button>Go</button>
			</analytics-event-tracker>
		`);
		tracker.dispatchEvent(new Event("click", { bubbles: true }));
		expect(window._paq).toEqual([]);
	});
});
