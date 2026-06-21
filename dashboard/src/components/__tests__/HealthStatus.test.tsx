import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { HealthStatus } from "../HealthStatus";

// Mock the entire health API module
vi.mock("../../api/health", () => ({
  useHealthQuery: vi.fn(),
}));

import { useHealthQuery } from "../../api/health";
const mockUseHealthQuery = vi.mocked(useHealthQuery);

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  return render(
    <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>
  );
}

describe("HealthStatus", () => {
  it("显示加载状态", () => {
    mockUseHealthQuery.mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
      refetch: vi.fn(),
      isFetching: true,
    } as unknown as ReturnType<typeof useHealthQuery>);

    renderWithQuery(<HealthStatus />);

    expect(screen.getByText("正在检查后端状态...")).toBeInTheDocument();
  });

  it("显示成功状态", async () => {
    mockUseHealthQuery.mockReturnValue({
      data: { status: "healthy", version: "0.1.0" },
      isLoading: false,
      error: null,
      refetch: vi.fn(),
      isFetching: false,
    } as unknown as ReturnType<typeof useHealthQuery>);

    renderWithQuery(<HealthStatus />);

    expect(screen.getByText("后端运行正常")).toBeInTheDocument();
    expect(screen.getByText(/healthy/)).toBeInTheDocument();
    expect(screen.getByText(/0\.1\.0/)).toBeInTheDocument();
  });

  it("显示错误状态", async () => {
    mockUseHealthQuery.mockReturnValue({
      data: undefined,
      isLoading: false,
      error: new Error("Health check failed: 503"),
      refetch: vi.fn(),
      isFetching: false,
    } as unknown as ReturnType<typeof useHealthQuery>);

    renderWithQuery(<HealthStatus />);

    expect(screen.getByText("后端连接失败")).toBeInTheDocument();
    expect(screen.getByText("重试")).toBeInTheDocument();
  });
});
