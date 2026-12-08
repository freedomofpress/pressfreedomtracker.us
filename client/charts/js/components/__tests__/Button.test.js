import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import Button from "../Button";

test("renders Button with mocked data", () => {
	const { container } = render(
		<Button label="test" selected={false} onClick={() => {}} />,
	);
	expect(container).toMatchSnapshot();
});

test("a selectable button is enabled and responds to clicks", () => {
	const onClick = jest.fn();
	render(<Button label="test" selected={false} onClick={onClick} />);
	const button = screen.getByRole("button", { name: "test" });
	expect(button.disabled).toBe(false);
	fireEvent.click(button);
	expect(onClick).toHaveBeenCalledTimes(1);
});

test("an unselectable button is disabled and ignores clicks", () => {
	const onClick = jest.fn();
	render(
		<Button
			label="test"
			selected={false}
			selectable={false}
			onClick={onClick}
		/>,
	);
	const button = screen.getByRole("button", { name: "test" });
	expect(button.disabled).toBe(true);
	fireEvent.click(button);
	expect(onClick).not.toHaveBeenCalled();
});

test("an unselectable button is described by its tooltip while hovered", () => {
	render(
		<Button
			label="test"
			selected={false}
			selectable={false}
			onClick={() => {}}
			tooltipIfUnselectable="No incidents"
		/>,
	);
	const button = screen.getByRole("button", { name: "test" });
	fireEvent.mouseEnter(button.parentElement);
	const tooltip = document.getElementById(
		button.getAttribute("aria-describedby"),
	);
	expect(tooltip.textContent).toBe("No incidents");
	fireEvent.mouseLeave(button.parentElement);
	expect(screen.queryByText("No incidents")).toBeNull();
	expect(button.hasAttribute("aria-describedby")).toBe(false);
});
