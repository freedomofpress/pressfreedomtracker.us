import React from "react";
import ReactDOM from "react-dom";

export default function Tooltip({ content, x, y, id }) {
	const offsetX = 10;
	const offletY = 60;
	return ReactDOM.createPortal(
		<div
			id={id}
			style={{
				position: "fixed",
				top: `${y - offletY}px`,
				left: `${x + offsetX}px`,
				backgroundColor: "white",
				border: "5px solid black",
				pointerEvents: "none",
				padding: 12,
				zIndex: 2,
			}}
		>
			{content}
		</div>,
		document.body,
	);
}
