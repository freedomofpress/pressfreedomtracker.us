/* trackEvent
 *
 * Send a custom event to Matomo analytics. This mirrors the behavior of the
 * <analytics-event-tracker> custom element (see analyticsEventTracker.js)
 * for code paths that need to fire events imperatively — for example, after
 * an asynchronous form submission has succeeded, where there is no single DOM
 * event to hang a declarative tracker off of.
 *
 * Arguments map to Matomo's trackEvent signature:
 *
 * - category: Matomo event category (e.g. "Subscription Source: Footer")
 * - action: Matomo event action (e.g. "Newsletter Subscribe")
 * - name: optional Matomo event name (e.g. the page URL)
 * - value: optional numeric value for the event
 *
 * If Matomo has not loaded (window._paq is undefined, as in development where
 * ANALYTICS_ENABLED is false) the event is logged to the console instead.
 */
export function trackEvent(category, action, name, value) {
	if (window._paq) {
		const params = ["trackEvent", category, action];
		if (name !== undefined) params.push(name);
		if (value !== undefined) params.push(value);
		window._paq.push(params);
	} else if (window.console) {
		console.info(
			`trackEvent: _paq is not defined. Would have sent event: ${category} ${action} ${name} ${value}`,
		);
	}
}
