// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SkillCertificate {

    struct Certificate {
        address user;
        string ipfsHash;
        uint256 issuedAt;
    }

    mapping(uint256 => Certificate) public certificates;
    uint256 public certificateCount;

    event CertificateIssued(
        uint256 indexed certId,
        address indexed user,
        string ipfsHash
    );

    function issueCertificate(
        address _user,
        string memory _ipfsHash
    ) public returns (uint256) {

        certificateCount++;

        certificates[certificateCount] = Certificate({
            user: _user,
            ipfsHash: _ipfsHash,
            issuedAt: block.timestamp
        });

        emit CertificateIssued(certificateCount, _user, _ipfsHash);

        return certificateCount;
    }
}
