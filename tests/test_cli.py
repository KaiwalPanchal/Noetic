"""Tests for the Typer CLI commands."""

from typer.testing import CliRunner
from noetic.cli import app

runner = CliRunner()


def test_cli_help():
  result = runner.invoke(app, ["--help"])
  assert result.exit_code == 0
  assert "Noetic" in result.output
  assert "doctor" in result.output
  assert "mcp" in result.output
  assert "eval" in result.output


def test_cli_eval():
  result = runner.invoke(app, ["eval"])
  assert result.exit_code == 0
  assert "GATE PASSED" in result.output


def test_cli_doctor():
  result = runner.invoke(app, ["doctor"])
  assert result.exit_code == 0
  assert "Model Context Protocol (MCP) Server" in result.output
  assert "Security Policy Gate" in result.output


def test_cli_eval_exposed_dataset_reports_development_status():
  result = runner.invoke(app, ["eval", "--dataset", "heldout"])
  assert result.exit_code == 0
  assert "development_exposed" in result.output
  assert runner.invoke(app, ["eval", "-q", "--dataset", "heldout", "--threshold", "1.01"]).exit_code == 1
