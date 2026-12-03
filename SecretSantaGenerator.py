#!/usr/bin/env python3
"""Generate Secret Santa assignments within categories and across families."""

import random
import sys
import re
import os
from datetime import datetime
from collections import Counter, defaultdict

def ensureDirectories():
    """
    Ensures required directories exist: input, debug, and output.
    """
    for folder in ["input", "debug", "output"]:
        if not os.path.exists(folder):
            os.makedirs(folder)

def moveInputFileToFolder(inputFile):
    """
    Moves the input file to the input folder if it is not already in the input folder.
    """
    inputFolder = "input/"

    # Ensure the input folder path is normalized
    inputFilePath = os.path.abspath(inputFile)
    inputFolderPath = os.path.abspath(inputFolder)

    if not inputFilePath.startswith(inputFolderPath):
        targetPath = os.path.join(inputFolder, os.path.basename(inputFile))
        if not os.path.exists(inputFolder):
            os.makedirs(inputFolder)
        os.rename(inputFile, targetPath)
        return targetPath

    # If already in the input folder, return the path as is
    return inputFile

def writeDebugInfo(messageType, message):
    """
    Logs debugging information to a single debug file with a timestamp and message type.
    """
    debugFile = "debug/allDebug.log"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(debugFile, 'a') as dbg:
        dbg.write(f"[{timestamp}] {messageType}: {message}\n")

def generateFileName(base, suffix):
    """
    Generates a unique file name with a timestamp.
    """
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"{base}-{suffix}-{timestamp}.txt"

def readInputFile(inputFilename):
    """
    Read participant details keyed by input line number.
    """
    participants = {}
    with open(inputFilename, 'r') as file:
        for lineNumber, line in enumerate(file, start=1):
            fields = line.strip().split(';')
            if len(fields) != 5:
                raise ValueError(f"Line {lineNumber} must contain five semicolon-separated fields.")
            email, firstName, lastName, family, category = fields
            participants[lineNumber] = {
                'email': email,
                'firstName': firstName,
                'lastName': lastName,
                'family': family,
                'category': category
            }
    return participants

def validateEmail(email):
    """
    Validates the email format using a regex pattern.
    """
    pattern = r'^[a-zA-Z0-9.%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validateInputData(participants):
    """
    Validates participant data for correctness and compliance with constraints.
    """
    writeDebugInfo("INFO", "Validating participant data.")

    if len(participants) < 3:
        writeDebugInfo("ERROR", "Insufficient participants (minimum 3 required).")
        return False, "Need at least 3 participants to avoid reciprocal matches."

    categoryGroups = defaultdict(list)

    for participantId, details in participants.items():
        email = details['email']
        if not validateEmail(email):
            writeDebugInfo("ERROR", f"Invalid email: {email}.")
            return False, f"Invalid email format: {email}."

        for field in ['firstName', 'lastName', 'family', 'category']:
            if not details.get(field):
                writeDebugInfo("ERROR", f"Missing field {field} for {email}.")
                return False, f"Missing {field} for {email}."

        categoryGroups[details['category']].append(participantId)

    for category, members in categoryGroups.items():
        if len(members) < 3:
            writeDebugInfo("ERROR", f"Category {category} has fewer than 3 participants.")
            return False, f"Category {category} needs at least 3 participants to avoid reciprocal matches."

    writeDebugInfo("INFO", "Validation successful.")
    return True, "Validation passed."

def matchParticipantsInCategory(participants):
    """Build a valid draw, then spread assignments across recipient families."""
    families = defaultdict(list)
    for participantId, details in participants.items():
        families[details['family']].append(participantId)

    groups = list(families.values())
    largestFamily = max(map(len, groups), default=0)
    if len(participants) < 3 or largestFamily * 2 > len(participants):
        return None

    random.shuffle(groups)
    groups.sort(key=len, reverse=True)
    for group in groups:
        random.shuffle(group)
    groupedIds = [participantId for group in groups for participantId in group]

    # Place the largest families first in alternating slots. Adjacent slots,
    # including the wraparound, then belong to different families.
    senders = groupedIds[:]
    evenSlots = (len(senders) + 1) // 2
    senders[::2] = groupedIds[:evenSlots]
    senders[1::2] = groupedIds[evenSlots:]

    # A single cycle of at least three participants has no reciprocal matches.
    receivers = senders[1:] + senders[:1]
    spreadFamilyAssignments(senders, receivers, participants)
    return dict(zip(senders, receivers))


def spreadFamilyAssignments(senders, receivers, participants):
    """Swap receivers while reducing or preserving repeated family pairings."""
    familyById = {participantId: details['family'] for participantId, details in participants.items()}
    if len(set(familyById.values())) <= 2:
        return

    pairCounts = Counter(
        (familyById[sender], familyById[receiver])
        for sender, receiver in zip(senders, receivers)
    )
    senderPositions = {sender: index for index, sender in enumerate(senders)}
    indices = range(len(senders))
    swapsPerParticipant = 24
    for _ in range(swapsPerParticipant * len(senders)):
        left, right = random.sample(indices, 2)
        leftSender = familyById[senders[left]]
        rightSender = familyById[senders[right]]
        leftReceiverId, rightReceiverId = receivers[left], receivers[right]
        leftReceiver = familyById[leftReceiverId]
        rightReceiver = familyById[rightReceiverId]

        if leftSender == rightReceiver or rightSender == leftReceiver:
            continue

        if (receivers[senderPositions[rightReceiverId]] == senders[left]
                or receivers[senderPositions[leftReceiverId]] == senders[right]):
            continue

        if leftSender != rightSender and leftReceiver != rightReceiver:
            oldLeft = (leftSender, leftReceiver)
            oldRight = (rightSender, rightReceiver)
            newLeft = (leftSender, rightReceiver)
            newRight = (rightSender, leftReceiver)

            # Moving one assignment out of a pair removes count - 1 repeats.
            removed = pairCounts[oldLeft] + pairCounts[oldRight] - 2
            added = pairCounts[newLeft] + pairCounts[newRight]
            if added > removed:
                continue

            pairCounts[oldLeft] -= 1
            pairCounts[oldRight] -= 1
            pairCounts[newLeft] += 1
            pairCounts[newRight] += 1

        receivers[left], receivers[right] = receivers[right], receivers[left]


def matchSecretSanta(participants):
    """Generate one complete draw or report the first infeasible category."""
    categories = defaultdict(dict)
    for participantId, details in participants.items():
        categories[details['category']][participantId] = details

    finalMatches = {}
    for category, group in categories.items():
        matches = matchParticipantsInCategory(group)
        if matches is None:
            message = f"Category {category} cannot be matched because one family has more than half its participants."
            writeDebugInfo("ERROR", message)
            return None, message
        finalMatches.update(matches)

    return finalMatches, None


def writeOutputFile(matches, participants, outputFile):
    """
    Writes the matches to an output file.
    """
    with open(outputFile, 'w') as file:
        for sender, receiver in matches.items():
            senderDetails = participants[sender]
            receiverDetails = participants[receiver]
            file.write(
                f"{senderDetails['firstName']},{senderDetails['lastName']},{senderDetails['email']},"
                f"{receiverDetails['firstName']},{receiverDetails['lastName']},{receiverDetails['email']}\n"
            )

def main():
    """Read participants, review a draw, and save it on confirmation."""
    ensureDirectories()
    inputFile = sys.argv[1] if len(sys.argv) > 1 else input("Enter the input file name: ")
    try:
        inputFile = moveInputFileToFolder(inputFile)
        writeDebugInfo("INFO", "Starting process.")
        participants = readInputFile(inputFile)
    except (OSError, ValueError) as error:
        print(f"Could not read participant file: {error}")
        return 1

    isValid, message = validateInputData(participants)
    if not isValid:
        print(message)
        return 1

    emailGroups = defaultdict(list)
    for participantId, details in participants.items():
        emailGroups[details['email'].casefold()].append(participantId)
    for participantIds in emailGroups.values():
        if len(participantIds) > 1:
            lines = ", ".join(map(str, participantIds))
            print(f"Warning: Shared email on input lines {lines}. Each row is included as a separate participant.")

    while True:
        matches, message = matchSecretSanta(participants)
        if matches is None:
            print(message)
            return 1

        print("\nProposed Matches:")
        for sender, receiver in matches.items():
            senderDetails = participants[sender]
            receiverDetails = participants[receiver]
            print(f"{senderDetails['firstName']} {senderDetails['lastName']} ({senderDetails['email']}) -> "
                  f"{receiverDetails['firstName']} {receiverDetails['lastName']} ({receiverDetails['email']})")

        confirmation = input("\nAre these matches acceptable? (Y/N): ").strip().lower()
        while confirmation not in ('y', 'yes', 'n', 'no'):
            confirmation = input("Please enter 'Y', 'N', 'Yes', or 'No': ").strip().lower()
        if confirmation in ('n', 'no'):
            print("Generating another draw...\n")
            continue

        base = os.path.splitext(os.path.basename(inputFile))[0]
        outputFile = os.path.join("output", generateFileName(base, "Matched"))
        writeOutputFile(matches, participants, outputFile)
        print(f"\nResults saved to {outputFile}. Check debug/allDebug.log for details.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
