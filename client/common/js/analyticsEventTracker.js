/* AnalyticsEventTracker
 *
 * This custom element listens for events from its child elements and sends
 * them to Matomo analytics. It wraps child elements and tracks user interactions
 * without requiring additional JavaScript setup for each trackable element.
 *
 * It supports the following attributes:
 *
 * - events: comma-separated list of event types to listen for (default: "click")
 * - category: Matomo event category (default: "General")
 * - action: Matomo event action (default: event type, e.g., "click")
 * - name: Matomo event name (default: target element's tag name)
 * - value: optional numeric value for the event
 *
 * IMPORTANT: This element only tracks events that bubble up from child elements.
 * Events that don't bubble (like focus/blur) or events with stopPropagation()
 * called on them will not be tracked.
 *
 * Example usage:
 *
 *     <analytics-event-tracker category="Navigation" action="menu-click" events="click">
 *         <button>Home</button>
 *         <a href="/about">About</a>
 *     </analytics-event-tracker>
 */
import { trackEvent } from "./analytics";

class AnalyticsEventTracker extends HTMLElement {
	connectedCallback() {
		const events = (this.getAttribute("events") || "click").split(",");

		events.forEach((eventType) => {
			this.addEventListener(eventType.trim(), (event) => {
				if (event.target === this) return;

				const category = this.getAttribute("category") || "General";
				const action = this.getAttribute("action") || event.type;
				const name =
					this.getAttribute("name") || event.target.tagName.toLowerCase();
				const value = this.getAttribute("value")
					? parseFloat(this.getAttribute("value"))
					: undefined;

				trackEvent(category, action, name, value);
			});
		});
	}
}

customElements.define("analytics-event-tracker", AnalyticsEventTracker);
