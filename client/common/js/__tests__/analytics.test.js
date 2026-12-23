import { trackEvent } from "../analytics";

describe("trackEvent", () => {
	afterEach(() => {
		delete window._paq;
		jest.restoreAllMocks();
	});

	it("pushes a fully-specified event to window._paq", () => {
		window._paq = [];
		trackEvent(
			"Subscription Source: Footer",
			"Newsletter Subscribe",
			"/some/page/",
			1,
		);
		expect(window._paq).toEqual([
			[
				"trackEvent",
				"Subscription Source: Footer",
				"Newsletter Subscribe",
				"/some/page/",
				1,
			],
		]);
	});

	it("omits the value when it is not provided", () => {
		window._paq = [];
		trackEvent("Action: Email", "Action Taken", "Some Action Page");
		expect(window._paq).toEqual([
			["trackEvent", "Action: Email", "Action Taken", "Some Action Page"],
		]);
	});

	it("includes a value of 0 (not treated as omitted)", () => {
		window._paq = [];
		trackEvent("Category", "Action", "name", 0);
		expect(window._paq).toEqual([
			["trackEvent", "Category", "Action", "name", 0],
		]);
	});

	it("omits both name and value when neither is provided", () => {
		window._paq = [];
		trackEvent("Category", "Action");
		expect(window._paq).toEqual([["trackEvent", "Category", "Action"]]);
	});

	it("appends to existing events rather than replacing them", () => {
		window._paq = [["trackPageView"]];
		trackEvent("Action: Call", "Action Taken", "Call Page", 1);
		expect(window._paq).toHaveLength(2);
		expect(window._paq[1]).toEqual([
			"trackEvent",
			"Action: Call",
			"Action Taken",
			"Call Page",
			1,
		]);
	});

	it("falls back to a console message when _paq is undefined", () => {
		const info = jest.spyOn(console, "info").mockImplementation(() => {});
		expect(window._paq).toBeUndefined();
		trackEvent(
			"Subscription Source: Action",
			"Newsletter Subscribe",
			"/action/",
			1,
		);
		expect(info).toHaveBeenCalledTimes(1);
		expect(info.mock.calls[0][0]).toContain("Newsletter Subscribe");
	});
});
