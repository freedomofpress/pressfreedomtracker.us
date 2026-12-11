import {
	computePosition,
	flip,
	shift,
	offset,
	autoUpdate,
} from "@floating-ui/dom";

class ShareDropdown extends HTMLElement {
	connectedCallback() {
		this.shareButton = this.querySelector(".share-button-toggle");
		this.shareMenu = this.querySelector(".share-menu");

		if (!this.shareButton || !this.shareMenu) return;

		this.position = this.dataset.position || "auto";
		this.shareUrl = this.dataset.shareUrl || window.location.href;
		this.shareTitle = this.dataset.shareTitle || document.title;

		this.menuItems = Array.from(
			this.shareMenu.querySelectorAll('[role="menuitem"]'),
		);
		this.cleanupFunction = null;
		this.copyStatusElement = this.querySelector(
			'[data-live-region-for="js-share-copy"]',
		);

		// Set up tabindex for all menu items
		this.menuItems.forEach((item) => {
			item.tabIndex = -1;
		});

		this.setupEventListeners();
		this.setupCopyFunctionality();
		this.setupMastodonShareFunctionality();
		this.setupNativeShare();
		this.setupPrintFunctionality();
	}

	setupFloatingPosition() {
		// Default to bottom-end with viewport-aware flipping unless data-position is set
		let placement = "bottom-end";
		const middleware = [
			offset({ mainAxis: 8, crossAxis: 2 }),
			shift({ padding: 8 }),
		];

		if (this.position === "auto") {
			middleware.push(flip());
		} else if (this.position === "top") {
			placement = "top-end";
		}

		const updatePosition = () => {
			computePosition(this.shareButton, this.shareMenu, {
				placement: placement,
				middleware: middleware,
			}).then(({ x, y }) => {
				Object.assign(this.shareMenu.style, {
					position: "absolute",
					left: `${x}px`,
					top: `${y}px`,
					transform: "",
					right: "auto",
					bottom: "auto",
				});

				this.setFocusToFirstMenuItem();
			});
		};

		return autoUpdate(this.shareButton, this.shareMenu, updatePosition);
	}

	setFocusToFirstMenuItem() {
		if (this.menuItems.length > 0) {
			this.menuItems.forEach((item) => (item.tabIndex = -1));
			this.menuItems[0].tabIndex = 0;
			this.menuItems[0].focus();
		}
	}

	setupEventListeners() {
		this.shareMenu.addEventListener("toggle", () => {
			if (this.shareMenu.matches(":popover-open")) {
				this.shareButton.setAttribute("aria-expanded", "true");
				this.cleanupFunction = this.setupFloatingPosition();
			} else {
				this.shareButton.setAttribute("aria-expanded", "false");
				this.shareButton.focus();
				if (this.cleanupFunction) {
					this.cleanupFunction();
					this.cleanupFunction = null;
				}
			}
		});

		this.shareMenu.addEventListener("keydown", (event) => {
			const currentIndex = this.menuItems.indexOf(event.target);

			switch (event.key) {
				case "ArrowDown": {
					event.preventDefault();
					const nextIndex =
						currentIndex < this.menuItems.length - 1 ? currentIndex + 1 : 0;
					this.menuItems[nextIndex].focus();
					break;
				}

				case "ArrowUp": {
					event.preventDefault();
					const prevIndex =
						currentIndex > 0 ? currentIndex - 1 : this.menuItems.length - 1;
					this.menuItems[prevIndex].focus();
					break;
				}

				case "Home":
					event.preventDefault();
					this.menuItems[0].focus();
					break;

				case "End":
					event.preventDefault();
					this.menuItems[this.menuItems.length - 1].focus();
					break;

				case "Escape":
					event.preventDefault();
					this.shareMenu.hidePopover();
					break;

				case "Tab":
					this.shareMenu.hidePopover();
					break;
			}
		});
	}

	setupCopyFunctionality() {
		this.querySelectorAll(".js-share-copy").forEach((copyButton) => {
			const label = copyButton.querySelector(".text");
			const defaultLabel = label.textContent;
			const iconCopy = copyButton.querySelector(".icon-copy");
			const iconDone = copyButton.querySelector(".icon-done");

			copyButton.addEventListener("click", () => {
				const showCopiedState = () => {
					label.textContent = "Copied";
					iconCopy?.classList.add("hidden");
					iconDone?.classList.remove("hidden");
					this.copyStatusElement &&
						(this.copyStatusElement.textContent = "Link copied to clipboard.");

					setTimeout(() => {
						label.textContent = defaultLabel;
						iconCopy?.classList.remove("hidden");
						iconDone?.classList.add("hidden");
						this.copyStatusElement && (this.copyStatusElement.textContent = "");
					}, 5000);
				};

				if (navigator.clipboard?.writeText) {
					navigator.clipboard
						.writeText(this.shareUrl)
						.then(showCopiedState)
						.catch(console.error);
				} else if (document.queryCommandSupported?.("copy")) {
					const textarea = document.createElement("textarea");
					textarea.value = this.shareUrl;
					textarea.style.position = "fixed";
					textarea.style.opacity = "0";
					document.body.appendChild(textarea);
					textarea.select();

					try {
						if (document.execCommand("copy")) {
							showCopiedState();
						}
					} catch (e) {
						console.error(e);
					} finally {
						document.body.removeChild(textarea);
					}
				}
			});
		});
	}

	setupNativeShare() {
		this.querySelectorAll(".js-share-native").forEach((nativeShareButton) => {
			if (!navigator.share) {
				nativeShareButton.closest("li, .share-pinned").style.display = "none";
				return;
			}

			nativeShareButton.addEventListener("click", async () => {
				const shareData = {
					title: this.shareTitle,
					url: this.shareUrl,
				};

				try {
					await navigator.share(shareData);
				} catch (error) {
					console.error("Share failed:", error);
				}
			});
		});
	}

	setupMastodonShareFunctionality() {
		this.querySelectorAll(".js-share-mastodon").forEach((shareButton) => {
			const shareText = shareButton.dataset.mastodonShareText;
			if (!shareText) return;

			shareButton.addEventListener("click", (event) => {
				event.preventDefault();

				const userInput = prompt(
					"Enter your Mastodon instance:",
					"mastodon.social",
				);
				if (userInput === null) return; // User cancelled

				const instanceHost = (userInput.trim() || "mastodon.social")
					.replace(/^https?:\/\//, "")
					.replace(/\/+$/, "");

				const shareUrl = `https://${instanceHost}/share?text=${shareText}`;
				window.open(shareUrl, "_blank", "noopener,noreferrer");
			});
		});
	}

	setupPrintFunctionality() {
		this.querySelectorAll(".js-share-print").forEach((printButton) => {
			printButton.addEventListener("click", () => {
				window.print();
			});
		});
	}

	disconnectedCallback() {
		if (this.cleanupFunction) {
			this.cleanupFunction();
		}
	}
}

customElements.define("share-dropdown", ShareDropdown);
