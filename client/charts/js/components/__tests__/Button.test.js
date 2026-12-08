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

test("an unselectable button still shows its tooltip on hover", () => {
	render(
		<Button
			label="test"
			selected={false}
			selectable={false}
			onClick={() => {}}
			tooltipIfUnselectable="No incidents"
		/>,
	);
	const wrapper = screen.getByRole("button", { name: "test" }).parentElement;
	fireEvent.mouseEnter(wrapper);
	expect(screen.getByText("No incidents")).toBeTruthy();
	fireEvent.mouseLeave(wrapper);
	expect(screen.queryByText("No incidents")).toBeNull();
});
