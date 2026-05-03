import { expect, test } from "@playwright/test";

test.describe("Collaboration baseline", () => {
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => {
      window.localStorage.setItem("arca_access_token", "test-token");
      window.localStorage.setItem("arca_workspace_id", "ws-1");
      window.localStorage.setItem("arca_user_id", "u1");
    });
    await page.route("**/api/v1/workspaces/members", async (route) => {
      if (route.request().method() === "GET") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify([
            { id: "u1", email: "owner@example.com", name: "Owner", role: "admin", isOwner: true }
          ])
        });
        return;
      }
      await route.continue();
    });
  });

  test("dashboard restore/share actions work with mocked API", async ({ page }) => {
    await page.route("**/api/v1/artifacts", async (route) => {
      if (route.request().method() === "GET") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify([{ id: "a1", name: "Dash 1", kind: "dashboard" }])
        });
        return;
      }
      await route.continue();
    });
    await page.route("**/api/v1/artifacts/a1/versions", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "v1", createdAt: new Date().toISOString(), promptUsed: "x" }])
      });
    });
    await page.route("**/api/v1/artifacts/a1/restore/v1", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ id: "v1", createdAt: new Date().toISOString(), promptUsed: "x" })
      });
    });
    let revokeCalled = false;
    const shareListItem = () => ({
      shareId: "sh1",
      shareUrl: "/shared/s1",
      expiresAt: new Date(Date.now() + 86400000).toISOString(),
      revoked: false,
      expired: false,
      createdAt: new Date().toISOString()
    });
    await page.route("**/api/v1/artifacts/a1/share", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          shareId: "sh1",
          token: "s1",
          shareUrl: "/shared/s1",
          expiresAt: new Date().toISOString()
        })
      });
    });
    await page.route(/\/api\/v1\/artifacts\/a1\/shares\/sh1(?:\?|$)/, async (route) => {
      if (route.request().method() === "DELETE") {
        revokeCalled = true;
        await route.fulfill({ status: 204, body: "" });
        return;
      }
      await route.continue();
    });
    await page.route(/\/api\/v1\/artifacts\/a1\/shares(?:\?|$)/, async (route) => {
      if (route.request().method() === "GET") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify([shareListItem()])
        });
        return;
      }
      await route.continue();
    });

    await page.goto("/dashboards");
    await page.getByTestId("dashboards-refresh-artifacts").click();
    await expect(page.getByText("Dash 1")).toBeVisible();
    await page.getByRole("button", { name: "Versões" }).click();
    await expect(page.getByRole("button", { name: "Restaurar" })).toBeVisible();
    await page.getByTestId("dashboard-restore-a1-v1").click();
    await expect(page.getByTestId("dashboard-confirm-restore-a1-v1")).toBeVisible();
    await page.getByTestId("dashboard-confirm-restore-a1-v1").click();
    await page.getByRole("button", { name: "Compartilhar" }).click();
    await expect(page.getByText("Link copiado:")).toBeVisible();
    await expect(page.getByText("Links públicos")).toBeVisible();
    await page.getByTestId("dashboard-revoke-share-a1-sh1").click();
    await expect(page.getByTestId("dashboard-confirm-revoke-share-a1-sh1")).toBeVisible();
    await page.getByTestId("dashboard-confirm-revoke-share-a1-sh1").click();
    await expect(page.getByText("Link de compartilhamento revogado.")).toBeVisible();
    expect(revokeCalled).toBeTruthy();
  });

  test("workspace members panel can add/update/remove member", async ({ page }) => {
    await page.unroute("**/api/v1/workspaces/members");
    let members = [
      { id: "u1", email: "owner@example.com", name: "Owner", role: "admin" as const, isOwner: true }
    ];
    let postCalled = false;
    let patchCalled = false;
    let deleteCalled = false;
    await page.route("**/api/v1/workspaces/members", async (route) => {
      if (route.request().method() === "GET") {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(members)
        });
        return;
      }
      if (route.request().method() === "POST") {
        postCalled = true;
        members = [
          ...members,
          {
            id: "u2",
            email: "member@example.com",
            name: "Member",
            role: "viewer" as const,
            isOwner: false
          }
        ];
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            id: "u2",
            email: "member@example.com",
            name: "Member",
            role: "viewer",
            isOwner: false
          })
        });
        return;
      }
      await route.continue();
    });
    await page.route("**/api/v1/workspaces/members/u2", async (route) => {
      if (route.request().method() === "PATCH") {
        patchCalled = true;
        members = members.map((member) =>
          member.id === "u2" ? { ...member, role: "editor" as const } : member
        );
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            id: "u2",
            email: "member@example.com",
            name: "Member",
            role: "editor",
            isOwner: false
          })
        });
        return;
      }
      if (route.request().method() === "DELETE") {
        deleteCalled = true;
        members = members.filter((member) => member.id !== "u2");
        await route.fulfill({ status: 204, body: "" });
        return;
      }
      await route.continue();
    });

    await page.goto("/dashboards");
    await expect(page.getByTestId("workspace-members-panel")).toBeVisible();
    await expect(page.getByTestId("workspace-member-owner-badge-u1")).toBeVisible();
    await expect(page.getByTestId("workspace-member-role-row-u1")).toBeDisabled();
    await expect(page.getByTestId("workspace-member-remove-row-u1")).toBeDisabled();
    await page.getByTestId("workspace-member-name-input").fill("Member");
    await page.getByTestId("workspace-member-email-input").fill("member@example.com");
    await page.getByTestId("workspace-member-add-button").click();
    await expect(page.getByText("Membro adicionado: member@example.com")).toBeVisible();
    await page.getByTestId("workspace-member-role-row-u2").selectOption("editor");
    await expect(page.getByText("Role atualizado: member@example.com -> editor")).toBeVisible();
    await page.getByTestId("workspace-member-remove-row-u2").click();
    await expect(page.getByTestId("workspace-member-confirm-remove-row-u2")).toBeVisible();
    await page.getByTestId("workspace-member-confirm-remove-row-u2").click();
    await expect(page.getByText("Membro removido do workspace.")).toBeVisible();

    members = [
      ...members,
      {
        id: "u3",
        email: "refresh@example.com",
        name: "Refresh",
        role: "viewer" as const,
        isOwner: false
      }
    ];
    await page.evaluate(() => window.dispatchEvent(new Event("arca:workspace-changed")));
    await expect(page.getByText("Refresh • refresh@example.com")).toBeVisible();
    expect(postCalled).toBeTruthy();
    expect(patchCalled).toBeTruthy();
    expect(deleteCalled).toBeTruthy();
  });

  test("dashboard page shows collaboration widgets", async ({ page }) => {
    await page.goto("/dashboards");
    await expect(page.getByText("Dashboard Builder")).toBeVisible();
    await expect(page.getByText("Dev Login")).toBeVisible();
    await expect(page.getByText("Realtime Feed")).toBeVisible();
    await expect(page.getByText("Audit Trail")).toBeVisible();
    await expect(page.getByText("Workspace Members")).toBeVisible();
  });

  test("slides page shows collaboration widgets", async ({ page }) => {
    await page.goto("/slides");
    await expect(page.getByText("Slide Builder")).toBeVisible();
    await expect(page.getByText("Dev Login")).toBeVisible();
    await expect(page.getByText("Realtime Feed")).toBeVisible();
    await expect(page.getByText("Audit Trail")).toBeVisible();
    await expect(page.getByText("Workspace Members")).toBeVisible();
  });

  test("shared token route renders not found for invalid token", async ({ page }) => {
    await page.goto("/shared/invalid-token");
    await expect(page.getByText("This page could not be found.")).toBeVisible();
  });
});
