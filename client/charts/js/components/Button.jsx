import React from "react";
import Tooltip from "./Tooltip";

const textStyle = {
	fontFamily: "var(--font-base)",
	fontWeight: "500",
	fontSize: "14px",
};

export default function Button({
	label,
	selected,
	selectable = true,
	onClick,
	tooltipIfUnselectable = null,
}) {
	const [hovered, setHovered] = React.useState(false);
	const [tooltipPosition, setTooltipPosition] = React.useState({ x: 0, y: 0 });
	const tooltipId = React.useId();
	const tooltipShown = hovered && !selectable && tooltipIfUnselectable;

	const updateTooltipPosition = (MouseEvent) => {
		setTooltipPosition({ x: MouseEvent.clientX, y: MouseEvent.clientY });
	};

	return (
		<>
			{tooltipShown && (
				<Tooltip
					id={tooltipId}
					x={tooltipPosition.x}
					y={tooltipPosition.y}
					content={
						<div
							style={{
								fontFamily: "var(--font-base)",
								fontSize: 12,
								fontWeight: 500,
							}}
						>
							{tooltipIfUnselectable}
						</div>
					}
				/>
			)}
			{/* React ignores onMouseEnter and onMouseMove on a disabled button, so
			disabled tooltip handling lives in a span wrapper */}
			<span
				style={{ display: "inline-block" }}
				onMouseMove={updateTooltipPosition}
				onMouseEnter={(e) => {
					updateTooltipPosition(e);
					setHovered(true);
				}}
				onMouseLeave={() => {
					setHovered(false);
				}}
			>
				<button
					className="btn btn-bordered"
					disabled={!selectable}
					aria-describedby={tooltipShown ? tooltipId : undefined}
					style={{
						marginBottom: 3,
						backgroundColor:
							selected || (hovered && selectable) ? "black" : "white",
						color:
							selected || (hovered && selectable)
								? "white"
								: selectable
									? "black"
									: "grey",
						cursor: selectable ? "pointer" : "default",
						minWidth: 50,
					}}
					onClick={onClick}
				>
					<p
						style={{
							margin: 0,
							fontFamily: textStyle.fontFamily,
							fontSize: textStyle.fontSize,
							fontWeight: textStyle.fontWeight,
						}}
					>
						{label}
					</p>
				</button>
			</span>
		</>
	);
}
